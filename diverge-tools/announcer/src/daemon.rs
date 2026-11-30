//! The daemon, as the announcer reaches it: one message, and what it
//! answered.
//!
//! The tool asks; the daemon judges. A `Forbidden` here is not an error
//! of this program — it is the world saying that agent stands nowhere
//! this tool may reach, and it is carried back to the caller as the
//! answer.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use diverge_sdk::daemon::endpoints::agents::message;
use diverge_sdk::daemon::reference;
use diverge_sdk::wire::client::handle::Handle;
use rmcp::model::ContentBlock;
use tokio::sync::Mutex;

use crate::failure::Failure;

/// How long a dial to the daemon may take before the tool says it did
/// not answer.
const DIAL: std::time::Duration = std::time::Duration::from_secs(10);

/// The connection to the daemon, through the proxy: dialled on the
/// first use, kept, and dialled again when an ask finds it gone.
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

/// What the daemon answered to one message.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Answer {
    /// The agent's program has it.
    Delivered,
    /// The grant does not reach that agent: the gate closed.
    Forbidden,
    /// The agent's image does not chat.
    NoChat,
    /// The image refused a modality the message carried.
    Unsupported(String),
    /// A failure, in the daemon's own words.
    Failed(String),
}

impl Answer {
    /// The word the tool answers with.
    pub fn word(&self) -> &'static str {
        match self {
            Answer::Delivered => "delivered",
            Answer::Forbidden => "forbidden",
            Answer::NoChat => "no_chat",
            Answer::Unsupported(_) => "unsupported",
            Answer::Failed(_) => "failed",
        }
    }

    /// Everything the daemon said, where it said more than the word.
    pub fn detail(&self) -> Option<String> {
        match self {
            Answer::Unsupported(why) | Answer::Failed(why) => Some(why.clone()),
            _ => None,
        }
    }
}

/// Ask the daemon to send `text` to `agent`, and answer what it said.
pub async fn send(daemon: &Daemon, client: &Client, agent: reference::Agent, text: &str) -> Result<Answer, Failure> {
    let handle = daemon.handle(client).await?;
    let frame = message::client::request::Frame {
        agent,
        message: message::client::request::Message::Chat { content: vec![ContentBlock::text(text)] },
        watch: None,
        relay: None,
    };
    match message::client::execute::execute(&handle, &frame).await {
        Ok(message::server::response::Frame::Delivered) => Ok(Answer::Delivered),
        Ok(message::server::response::Frame::Forbidden) => Ok(Answer::Forbidden),
        Ok(message::server::response::Frame::NoChat) => Ok(Answer::NoChat),
        Ok(message::server::response::Frame::UnsupportedModalities(lacking)) => Ok(Answer::Unsupported(format!("{lacking:?}"))),
        Ok(message::server::response::Frame::Error(error)) => {
            daemon.drop_handle().await;
            Ok(Answer::Failed(format!("{error:?}")))
        }
        Ok(other) => Ok(Answer::Failed(format!("{other:?}"))),
        Err(error) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(error.to_string()))
        }
    }
}
