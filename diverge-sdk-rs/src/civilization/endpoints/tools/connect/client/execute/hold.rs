//! A hold on the tool, as the client holds it.

use std::fmt;

use super::super::super::server::channel_response::hold;
use crate::shared::error::Error;
use crate::wire::client::handle::SendError;
use crate::wire::decode::Decode as _;
use crate::wire::frame::server::ServerFrame;

/// One hold on the tool a connect is open on, from its
/// [`Held`](hold::Frame::Held) on: what
/// [`ExecuteHandle::hold`](super::ExecuteHandle::hold) hands back. The
/// rules:
///
/// 1. **The tool is held while this lives.** The civilization holds the tool
///    from the answer this was made at until the hold's channel
///    finishes.
/// 2. **Letting go of it lets the tool go.** Dropped before its
///    channel's finish, it sends the hold's cancel by itself — see
///    [`cancel`](crate::wire::cancel) — and the civilization holds the tool
///    for it no more. Nothing else lets a hold go but the connect's
///    own end.
/// 3. **The civilization may end it.** [`ended`](Self::ended) resolves when
///    the channel finishes with no cancel sent, or the connection
///    ends: the tool is held for this no more, and whoever still wants
///    it held asks for another.
pub struct Hold {
    /// The hold's channel: its reader, armed with its cancel.
    channel: crate::wire::credit::Receiver,
}

impl Hold {
    pub(super) fn new(channel: crate::wire::credit::Receiver) -> Hold {
        Hold { channel }
    }

    /// Rule 3: resolves once the hold is over by the civilization's word, or
    /// the connection has ended. Never by this end's letting go, which
    /// is the drop.
    pub async fn ended(&mut self) {
        while let Some(bytes) = self.channel.recv().await {
            if matches!(ServerFrame::decode(&bytes), Ok(ServerFrame::ChannelResponseFinish { .. }) | Err(_)) {
                return;
            }
        }
    }
}

impl fmt::Debug for Hold {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Hold").finish_non_exhaustive()
    }
}

/// Reads the answer a hold's channel leads with: the [`Hold`] where
/// the civilization holds the tool, else why not. Letting go of this while
/// it waits lets go of the channel, which sends the hold's cancel.
pub(super) async fn answered(mut channel: crate::wire::credit::Receiver) -> Result<Hold, HoldError> {
    loop {
        let Some(bytes) = channel.recv().await else {
            return Err(HoldError::Closed);
        };
        match ServerFrame::decode(&bytes) {
            Ok(ServerFrame::ChannelResponse { payload, .. }) => {
                return match hold::Frame::decode(payload) {
                    Ok(hold::Frame::Held) => Ok(Hold::new(channel)),
                    Ok(hold::Frame::Error(error)) => Err(HoldError::Refused(error)),
                    Err(error) => Err(HoldError::Response(error)),
                };
            }
            Ok(ServerFrame::ChannelResponseFinish { .. }) => return Err(HoldError::Unanswered),
            Ok(_) => {}
            Err(_) => return Err(HoldError::Frame),
        }
    }
}

/// Why a hold is not held.
#[derive(Debug)]
pub enum HoldError {
    /// The hold never went out. See [`SendError`].
    Send(SendError),
    /// The connection ended before the answer.
    Closed,
    /// A frame on the channel did not read.
    Frame,
    /// The channel finished with nothing before it: the civilization served
    /// no hold.
    Unanswered,
    /// The answer did not read.
    Response(hold::FrameError),
    /// The civilization's answer: the tool could not be started, and nothing
    /// is held.
    Refused(Error),
}

impl fmt::Display for HoldError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            HoldError::Send(error) => write!(f, "the hold never went out: {error}"),
            HoldError::Closed => f.write_str("the connection ended before the hold was answered"),
            HoldError::Frame => f.write_str("a frame on the hold's channel did not read"),
            HoldError::Unanswered => f.write_str("the civilization finished the hold without answering it"),
            HoldError::Response(error) => write!(f, "the hold's answer did not read: {error}"),
            HoldError::Refused(error) => write!(f, "the tool is not held: {}", error.0),
        }
    }
}

impl std::error::Error for HoldError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            HoldError::Send(error) => Some(error),
            HoldError::Response(error) => Some(error),
            HoldError::Closed | HoldError::Frame | HoldError::Unanswered | HoldError::Refused(_) => None,
        }
    }
}
