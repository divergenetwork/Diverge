//! What a client's channel request frame carries for a terminal: its
//! input, as [`terminal`](crate::shared::containers::terminal) states it.

pub use crate::shared::containers::terminal::input::{Input as Frame, InputError as FrameError};

/// What the request says of cancels: the input's, as the frame is.
pub const CANCELS: crate::wire::cancel::Cancels = crate::shared::containers::terminal::input::CANCELS;
