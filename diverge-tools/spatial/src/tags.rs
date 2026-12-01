//! The daemon, as the tool reaches it: a tag put on and taken off.
//!
//! A place is real only because the daemon's record says so. This
//! module is the only thing in the tool that changes anything outside
//! its own database, and it changes exactly one thing: the tags on the
//! agent that called — the tags the plane declared, and no others.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use diverge_sdk::daemon::endpoints::agents::tag;
use diverge_sdk::daemon::endpoints::agents::untag;
use diverge_sdk::daemon::reference;
use diverge_sdk::wire::client::handle::Handle;
use tokio::sync::Mutex;

use crate::caller::AgentRef;
use crate::failure::Failure;

/// How long a dial to the daemon may take before the tool says it did
/// not answer: a tool that waits on a dead proxy forever is worse than
/// one that says so and lets the caller stand where it stood.
const DIAL: std::time::Duration = std::time::Duration::from_secs(10);

/// The connection to the daemon, through the proxy, served under the
/// tool's own grants — tagging and untagging agents: dialled on the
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

/// The agent, as a reference the daemon takes: by its template and its
/// index, which name it once and for all.
fn reference_of(agent: &AgentRef) -> reference::Agent {
    reference::Agent::TemplateIndex { template: agent.template.clone(), index: agent.index }
}

/// Put `tags` on the agent. The daemon's answer is read every way it
/// can come: the tags are on; the agent is not there; the grant does
/// not reach; a failure.
pub async fn put(daemon: &Daemon, client: &Client, agent: &AgentRef, tags: &[String]) -> Result<(), Failure> {
    if tags.is_empty() {
        return Ok(());
    }
    let handle = daemon.handle(client).await?;
    let request = tag::client::request::Frame { agent: reference_of(agent), tags: tags.to_vec(), relay: None };
    match tag::client::execute::execute(&handle, &request).await {
        Ok(tag::server::response::Frame::Tagged) => Ok(()),
        Ok(tag::server::response::Frame::NotFound) => Err(Failure::NoAgent),
        Ok(tag::server::response::Frame::Forbidden) => Err(Failure::Refused { tag: tags.join(", "), why: "the daemon's answer was Forbidden: this tool's declared grant does not reach this agent or these tags".to_string() }),
        Ok(tag::server::response::Frame::Error(error)) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(format!("{error:?}")))
        }
        Err(error) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(error.to_string()))
        }
    }
}

/// Take `tags` off the agent. A tag it does not hold is not a failure,
/// as the daemon states.
pub async fn take(daemon: &Daemon, client: &Client, agent: &AgentRef, tags: &[String]) -> Result<(), Failure> {
    if tags.is_empty() {
        return Ok(());
    }
    let handle = daemon.handle(client).await?;
    let request = untag::client::request::Frame { agent: reference_of(agent), tags: tags.to_vec(), relay: None };
    match untag::client::execute::execute(&handle, &request).await {
        Ok(untag::server::response::Frame::Untagged) => Ok(()),
        Ok(untag::server::response::Frame::NotFound) => Err(Failure::NoAgent),
        Ok(untag::server::response::Frame::Forbidden) => Err(Failure::Refused { tag: tags.join(", "), why: "the daemon's answer was Forbidden: this tool's declared grant does not reach this agent or these tags".to_string() }),
        Ok(untag::server::response::Frame::Error(error)) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(format!("{error:?}")))
        }
        Err(error) => {
            daemon.drop_handle().await;
            Err(Failure::Daemon(error.to_string()))
        }
    }
}
