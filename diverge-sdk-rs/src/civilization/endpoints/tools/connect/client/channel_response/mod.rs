//! What the holder of a connect answers a message with.
//!
//! [`Frame`] is the answer to a
//! [`Message`](super::super::server::channel_request::Message) the
//! civilization sends over the connect: what an
//! [`agents::message`](crate::civilization::endpoints::agents::message)
//! answers, frame for frame, then the channel's finish. A
//! [`MessageCancel`](super::super::server::channel_request::MessageCancel)
//! is answered by a bare finish and has no frame here.

mod frame;

pub use frame::*;
