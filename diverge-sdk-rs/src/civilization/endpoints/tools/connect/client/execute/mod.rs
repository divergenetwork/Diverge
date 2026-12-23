//! Performing a tools connect: the exchange, rather than the
//! description of it.
//!
//! [`execute`] opens the scope and reads the one answer; what it hands
//! back is an [`ExecuteHandle`], the scope held, with every channel a
//! client may open on it as a method. It answers what the civilization asks
//! on the connect as a caller that serves no message does.
//! [`execute_attended`] hands those asks back instead, as [`Asks`]:
//! what a civilization that holds the connect for an agent serves.
//!
//! Its own files are flattened into it, so everything is named through
//! this module and not through the file it lives in.

mod asks;
mod execute;
mod execute_handle;
mod hold;

pub use asks::{Answers, Ask, Asks};
pub use execute::*;
pub use execute_handle::*;
pub use hold::{Hold, HoldError};
