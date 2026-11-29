//! One channel a caller opened inside a scope, and what comes back.

use crate::wire::credit::Receiver;

/// A channel that has been opened inside a scope, and what comes back
/// on it.
///
/// What
/// [`Handle::send_channel_request`](super::handle::Handle::send_channel_request)
/// gives back. The request has gone out, and the router is holding the
/// other end of [`response_receiver`](Self::response_receiver).
///
/// The number is this end's. The server counts its own channels
/// separately and from zero, so a server's channel `1` and this one are
/// unrelated — which is why they never share a stream.
///
/// # Letting go
///
/// Where the scope's request gives this channel a cancel of its own,
/// [`response_receiver`](Self::response_receiver) dropped before the
/// channel's finish sends it, and the server ends the answer where it
/// arrives. A channel with none is not stopped apart from its scope:
/// dropping its receiver sends nothing. See
/// [`cancel`](crate::wire::cancel).
#[derive(Debug)]
pub struct Channel {
    /// The channel's number, chosen by this end.
    ///
    /// Meaningful only inside the scope it was opened in. Free for
    /// reuse once the channel closes.
    pub channel: u32,
    /// The server's answer, frame by frame.
    ///
    /// Whole frames, headers included. Ends at the finish frame; the
    /// channel closing without one means the connection went first, or
    /// the scope did.
    pub response_receiver: Receiver,
}
