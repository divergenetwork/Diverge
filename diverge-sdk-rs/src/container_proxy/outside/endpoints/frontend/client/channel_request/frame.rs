//! What a client's channel request frame carries for a frontend
//! request: its input, as [`frontend`](crate::shared::containers::frontend) states it.

pub use crate::shared::containers::frontend::input::{Input as Frame, InputError as FrameError};

/// What the request says of cancels: the input's, as the frame is.
pub const CANCELS: crate::wire::cancel::Cancels = crate::shared::containers::frontend::input::CANCELS;
