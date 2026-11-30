//! Why a call did not do what it was asked.

use std::fmt;

/// A tool call's failure, said to the calling agent as the tool's
/// error result. A refusal by the daemon is **not** one of these: it is
/// an answer, and it is carried in the result so the caller can see
/// what the world said.
#[derive(Debug)]
pub enum Failure {
    /// The tool's parameters are not what it takes.
    Parameters(String),
    /// The daemon could not be reached, or answered its own failure.
    Daemon(String),
}

impl fmt::Display for Failure {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Failure::Parameters(why) => write!(f, "the parameters are not what this tool takes: {why}"),
            Failure::Daemon(why) => write!(f, "the daemon could not be reached or answered a failure: {why}"),
        }
    }
}

impl std::error::Error for Failure {}
