//! Why a call did not do what it was asked.

use std::fmt;

/// A request's failure, said to the program's caller as the answer.
///
/// The parameters' and the arguments' variants are kept though the page
/// never makes one — the registration's and the API's checks answer with
/// their own words — because a failure should read the same everywhere.
#[allow(dead_code)]
#[derive(Debug)]
pub enum Failure {
    /// The request's parameters are not what it takes.
    Parameters(String),
    /// The arguments are not a plane: said at registration.
    Arguments(String),
    /// The daemon could not be reached, or answered its own failure.
    Daemon(String),
}

impl fmt::Display for Failure {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Failure::Parameters(why) => write!(f, "the request is not what this tool takes: {why}"),
            Failure::Arguments(why) => write!(f, "the arguments are not a plane: {why}"),
            Failure::Daemon(why) => write!(f, "the daemon could not be reached or answered a failure: {why}"),
        }
    }
}

impl std::error::Error for Failure {}
