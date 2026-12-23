//! Where a message's answers go.

use diverge_sdk::civilization::endpoints::agents::message::client::channel_request;
use diverge_sdk::civilization::endpoints::agents::message::server::response::Frame;
use diverge_sdk::civilization::endpoints::tools::connect::client::execute::Answers;
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;
use tokio::sync::watch;

use crate::serve::logs::cancel;
use crate::serve::reply;

/// Where the answers to one message go, and how the asker says it
/// wants no more of them: the two places a message is asked from. The
/// answers are the same frames either way, so one piece of code gives
/// them.
pub enum Sink<'a> {
    /// A request of its own: the answers are the scope's responses,
    /// and the asker's cancel is the scope's.
    Scope(&'a ScopeHandle),
    /// A message a tool sent over the connect held for the agent: the
    /// answers are responses on the channel the tool's civilization opened
    /// for it, and the asker's cancel is that civilization's word, told
    /// through `cancelled`.
    Channel {
        /// What answers the connect's asks.
        answers: &'a Answers,
        /// The channel the message came on.
        channel: u32,
        /// `true` once the tool wants no more; gone with the connect.
        cancelled: watch::Receiver<bool>,
    },
}

impl Sink<'_> {
    /// One answer.
    pub async fn send(&self, frame: &Frame) {
        match self {
            Sink::Scope(scope) => reply::reply(scope, frame).await,
            Sink::Channel { answers, channel, .. } => {
                let _ = answers.send(*channel, frame).await;
            }
        }
    }

    /// Resolves once the answer is wanted no more: the asker
    /// cancelled, or is gone — its connection, or the connect the
    /// message came over. What a watch waits on beside the log.
    pub async fn cancelled(&self) {
        match self {
            Sink::Scope(scope) => {
                cancel(scope, is_cancel).await;
            }
            Sink::Channel { answers, channel, cancelled } => {
                let mut cancelled = cancelled.clone();
                let told = async {
                    while !*cancelled.borrow_and_update() {
                        if cancelled.changed().await.is_err() {
                            return;
                        }
                    }
                };
                tokio::select! {
                    () = told => {}
                    () = answers.over(*channel) => {}
                }
            }
        }
    }
}

/// Whether a channel request's payload is a message's cancel.
fn is_cancel(payload: &[u8]) -> bool {
    matches!(channel_request::Frame::decode(payload), Ok(channel_request::Frame::Cancel))
}
