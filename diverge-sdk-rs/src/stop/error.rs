//! Why a stop could not be heard, or asked for.

use std::fmt;
use std::io;

use crate::file_lock;

/// What [`listen`](super::listen) and [`ask`](super::ask) fail with.
#[derive(Debug)]
pub enum Error {
    /// What is listened on could not be made: on Unix, among the rest, the
    /// root's path is longer than a socket's may be.
    Listen(io::Error),
    /// The lock file could not be read for its holder.
    Lock(file_lock::Error),
    /// The lock file names no process: the program that holds it is still
    /// starting.
    Starting,
    /// The program could not be connected to.
    Connect(io::Error),
    /// The connection failed before the program answered.
    Exchange(io::Error),
    /// The program answered with something else.
    Answer,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Listen(error) => write!(f, "the stop could not be listened for: {error}"),
            Error::Lock(error) => write!(f, "{error}"),
            Error::Starting => write!(f, "the program is still starting, and hears no stop yet"),
            Error::Connect(error) => write!(f, "the program could not be asked to stop: {error}"),
            Error::Exchange(error) => write!(f, "the program did not answer the stop: {error}"),
            Error::Answer => write!(f, "the program's answer to the stop is not one"),
        }
    }
}

impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Error::Listen(error) | Error::Connect(error) | Error::Exchange(error) => Some(error),
            Error::Lock(error) => Some(error),
            Error::Starting | Error::Answer => None,
        }
    }
}
