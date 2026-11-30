//! The daemon, as the steward reaches it: who stands where, and one
//! message.
//!
//! The steward reads the agents' tags — the plane's own record of who is
//! inside — and asks the daemon to send a message. It decides nothing: a
//! message to an agent outside the room is refused by the daemon under
//! the same grant the announcer holds.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use diverge_sdk::daemon::endpoints::agents::list;
use diverge_sdk::daemon::endpoints::agents::message;
use diverge_sdk::daemon::reference;
use diverge_sdk::wire::client::handle::Handle;
use futures_util::StreamExt as _;
use rmcp::model::ContentBlock;
use tokio::sync::Mutex;

use crate::failure::Failure;

/// How long a dial to the daemon may take.
const DIAL: std::time::Duration = std::time::Duration::from_secs(10);

/// One agent, as the page shows it.
#[derive(Debug, Clone, serde::Serialize)]
pub struct Who {
    /// Its name, or its key where it has none.
    pub name: String,
    /// The template it was made from.
    pub template: String,
    /// Its index among the agents of that template.
    pub index: u64,
    /// Its tags, sorted.
    pub tags: Vec<String>,
}

/// The connection to the daemon, through the proxy.
#[derive(Default)]
pub struct Daemon {
    handle: Arc<Mutex<Option<Handle>>>,
}

impl Daemon {
    /// The handle: the one held, or a new one dialled.
    pub async fn handle(&self, client: &Client) -> Result<Handle, Failure> {
        let mut held = self.handle.lock().await;
        if let Some(handle) = held.as_ref() {
            return Ok(handle.clone());
        }
        let handle = tokio::time::timeout(DIAL, client.daemon())
            .await
            .map_err(|_| Failure::Daemon(format!("the daemon did not answer within {}s", DIAL.as_secs())))?
            .map_err(|error| Failure::Daemon(error.to_string()))?;
        *held = Some(handle.clone());
        Ok(handle)
    }

    /// Forget the held connection, so the next ask dials again.
    pub async fn drop_handle(&self) {
        *self.handle.lock().await = None;
    }
}

/// Every agent the steward may see, with its tags: who stands where.
pub async fn agents(daemon: &Daemon, client: &Client) -> Result<Vec<Who>, Failure> {
    let handle = daemon.handle(client).await?;
    let request = list::client::request::Frame::default();
    let (mut frames, cancel) = match list::client::execute::execute(&handle, &request).await {
        Ok(opened) => opened,
        Err(error) => {
            daemon.drop_handle().await;
            return Err(Failure::Daemon(error.to_string()));
        }
    };
    let mut found: Vec<Who> = Vec::new();
    while let Some(frame) = frames.next().await {
        match frame {
            Ok(list::server::response::Frame::Added(agent)) => found.push(who(agent)),
            Ok(list::server::response::Frame::Changed(agent)) => {
                let fresh = who(agent);
                if let Some(slot) = found.iter_mut().find(|one| one.template == fresh.template && one.index == fresh.index) {
                    *slot = fresh;
                }
            }
            Ok(list::server::response::Frame::Removed(agent)) => {
                found.retain(|one| !(one.template == agent.template && one.index == agent.index));
            }
            Ok(list::server::response::Frame::Listed) => break,
            Ok(list::server::response::Frame::Forbidden) => {
                let _ = cancel.cancel().await;
                return Err(Failure::Daemon("the daemon granted this tool no `list` over agents".to_string()));
            }
            Ok(list::server::response::Frame::Error(error)) => {
                let _ = cancel.cancel().await;
                return Err(Failure::Daemon(format!("{error:?}")));
            }
            Err(error) => {
                daemon.drop_handle().await;
                return Err(Failure::Daemon(error.to_string()));
            }
        }
    }
    let _ = cancel.cancel().await;
    Ok(found)
}

/// One listed agent, as the page shows it.
fn who(agent: list::server::response::Agent) -> Who {
    Who {
        name: agent.name.clone().unwrap_or_else(|| format!("{}#{}", agent.template, agent.index)),
        template: agent.template,
        index: agent.index,
        tags: agent.tags,
    }
}

/// What the daemon answered to one message.
#[derive(Debug, Clone, PartialEq, Eq, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Answer {
    /// The agent's program has it.
    Delivered,
    /// The grant does not reach that agent.
    Forbidden,
    /// The agent's image does not chat.
    NoChat,
    /// A failure, in the daemon's words.
    Failed(String),
}

/// Ask the daemon to send `text` to one agent — by its template and its
/// index, which name it once and for all — and answer what it said.
pub async fn send(daemon: &Daemon, client: &Client, template: &str, index: u64, text: &str) -> Result<Answer, Failure> {
    let handle = daemon.handle(client).await?;
    let frame = message::client::request::Frame {
        agent: reference::Agent::TemplateIndex { template: template.to_string(), index },
        message: message::client::request::Message::Chat { content: vec![ContentBlock::text(text)] },
        watch: None,
        relay: None,
    };
    match message::client::execute::execute(&handle, &frame).await {
        Ok(message::server::response::Frame::Delivered) => Ok(Answer::Delivered),
        Ok(message::server::response::Frame::Forbidden) => Ok(Answer::Forbidden),
        Ok(message::server::response::Frame::NoChat) => Ok(Answer::NoChat),
        Ok(message::server::response::Frame::Error(error)) => Ok(Answer::Failed(format!("{error:?}"))),
        Ok(other) => Ok(Answer::Failed(format!("{other:?}"))),
        Err(error) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(error.to_string()))
        }
    }
}
