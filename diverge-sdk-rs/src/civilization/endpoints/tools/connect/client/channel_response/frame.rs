//! What a client's channel response frame carries on a connect's
//! message channel.

/// A message's answer: its fate, or — watched — what the agent's log
/// took of it. The answer an
/// [`agents::message`](crate::civilization::endpoints::agents::message)
/// gives on its scope, since the exchange is the same one carried
/// over a connect: see its
/// [`Frame`](crate::civilization::endpoints::agents::message::server::response::Frame).
///
/// An alias rather than a re-export: the path says this channel's
/// answer lives here, and it does.
pub type Frame = crate::civilization::endpoints::agents::message::server::response::Frame;
