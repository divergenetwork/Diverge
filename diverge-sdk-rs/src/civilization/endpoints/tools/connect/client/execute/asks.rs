//! What the civilization asks on a connect, and the answers to it.

use super::super::super::server::channel_request;
use super::super::channel_response;
use crate::wire::client::handle::{Handle, SendError};
use crate::wire::credit::Receiver;
use crate::wire::decode::Decode as _;
use crate::wire::encode::{Encode as _, Writer};
use crate::wire::frame;

/// One thing the civilization asked on a connect, with the number of the
/// channel it opened to ask it: what an answer quotes.
#[derive(Debug, Clone, PartialEq)]
pub enum Ask {
    /// The tool asks the agent the connect is held for something.
    Message {
        /// The channel the answers go on.
        channel: u32,
        /// What is asked.
        message: channel_request::Message,
    },
    /// The tool wants no more of a message's watch.
    MessageCancel {
        /// The channel, to be finished and nothing else.
        channel: u32,
        /// Which message.
        cancel: channel_request::MessageCancel,
    },
}

/// The channels the civilization opens on one connect, in the order it
/// opened them: what [`execute_attended`](super::execute_attended)
/// hands back beside the tool. The rules:
///
/// 1. **[`AHEAD`](crate::AHEAD) at a time.** The civilization may have at
///    most [`AHEAD`](crate::AHEAD) asks on their way that this end has
///    not taken: it sends another only once this end has taken one. So
///    an ask is taken as soon as it is there, and answered on a task of
///    the taker's own; asks held untaken hold back every ask behind
///    them, a cancel among them.
/// 2. **An ask that does not read** is one this end cannot serve: its
///    channel is finished with nothing before it, here, and it is not
///    handed on.
/// 3. **Ended with the scope.** [`next`](Self::next) is `None` once
///    the connect is over, however it ended.
#[derive(Debug)]
pub struct Asks {
    requests: Receiver,
    answers: Answers,
}

impl Asks {
    pub(super) fn new(requests: Receiver, handle: Handle, scope: u32) -> Asks {
        Asks { requests, answers: Answers { handle, scope } }
    }

    /// The next ask: rules 1 to 3.
    pub async fn next(&mut self) -> Option<Ask> {
        loop {
            let bytes = self.requests.recv().await?;
            let Ok(frame::server::ServerFrame::ChannelRequest { channel, payload, .. }) = frame::server::ServerFrame::decode(&bytes) else {
                continue;
            };
            match channel_request::Frame::decode(payload) {
                Ok(channel_request::Frame::Message(message)) => return Some(Ask::Message { channel, message }),
                Ok(channel_request::Frame::MessageCancel(cancel)) => return Some(Ask::MessageCancel { channel, cancel }),
                // Rule 2.
                Err(_) => self.answers.finish(channel).await,
            }
        }
    }

    /// What answers the asks: cheap to clone, one for each task that
    /// answers.
    pub fn answers(&self) -> Answers {
        self.answers.clone()
    }
}

/// The answering half of a connect's asks: every answer names the
/// channel its [`Ask`] came on.
#[derive(Debug, Clone)]
pub struct Answers {
    handle: Handle,
    scope: u32,
}

impl Answers {
    /// One answer on a message's channel. An error says no later
    /// answer will go out either: the connect is over.
    pub async fn send(&self, channel: u32, answer: &channel_response::Frame) -> Result<(), SendError> {
        let mut payload = Vec::new();
        if answer.encode(&mut Writer::new(&mut payload)).is_err() {
            return Ok(());
        }
        self.handle.send_channel_response(self.scope, channel, &payload).await
    }

    /// The channel's finish: the answer is whole. Sent for every ask,
    /// one answered with nothing among them.
    pub async fn finish(&self, channel: u32) {
        let _ = self.handle.send_channel_response_finish(self.scope, channel).await;
    }

    /// Resolves once the answer on `channel` is over before its own
    /// finish: the connect finished, or the connection ended. What an
    /// answer that follows a source of its own — a watch — waits on
    /// beside that source.
    pub async fn over(&self, channel: u32) {
        self.handle.answer_over(self.scope, channel).await;
    }
}

/// Answer every ask on a connect whose caller serves no message: a message
/// with [`NotConnected`](channel_response::Frame::NotConnected), a
/// cancel with nothing, each then finished. What
/// [`execute`](super::execute) runs for a connect made by hand, so
/// that the civilization's asks are always taken and always answered.
pub(super) async fn refuse(mut asks: Asks) {
    let answers = asks.answers();
    while let Some(ask) = asks.next().await {
        let answers = answers.clone();
        tokio::spawn(async move {
            match ask {
                Ask::Message { channel, .. } => {
                    let _ = answers.send(channel, &channel_response::Frame::NotConnected).await;
                    answers.finish(channel).await;
                }
                Ask::MessageCancel { channel, .. } => answers.finish(channel).await,
            }
        });
    }
}
