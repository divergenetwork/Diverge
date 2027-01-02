//! Why a program could not be started or stopped.

use std::fmt;
use std::io;
use std::path::PathBuf;
use std::process::ExitStatus;

use diverge_sdk::{file_lock, stop};

use super::Program;

/// What [`start`](super::start) and [`stop`](super::stop) fail with:
/// the lock, the binary, the child, the stop, or stdout.
#[derive(Debug)]
pub enum Error {
    /// The root's lock could not be probed, or the lock file could not
    /// be read for its holder.
    Lock(file_lock::Error),
    /// A program already holds the root: the one named, by the process
    /// id it left in the lock file, where it left one.
    Running {
        /// Which program.
        program: Program,
        /// What its holder wrote in the lock file.
        holder: Option<String>,
    },
    /// Where this executable is could not be found, so the program's
    /// binary beside it could not be.
    Executable(io::Error),
    /// The log file could not be made, or its handle cloned.
    Io {
        /// What could not be.
        path: PathBuf,
        /// Why.
        source: io::Error,
    },
    /// The program's binary could not be spawned: not there, not
    /// runnable.
    Spawn {
        /// The binary.
        path: PathBuf,
        /// Why.
        source: io::Error,
    },
    /// Whether the child had exited could not be asked.
    Wait(io::Error),
    /// The program exited before it held the root's lock: how, and
    /// what it wrote to its log.
    Died {
        /// Which program.
        program: Program,
        /// How it exited.
        status: ExitStatus,
        /// The whole of its log.
        log: String,
    },
    /// The program could not be asked to stop.
    Stop(stop::Error),
    /// The program to be killed has not written its process id in the
    /// lock file yet: it is still starting.
    Starting,
    /// The operating system would not have the program killed: it is
    /// another user's, among the rest.
    Kill(io::Error),
    /// Stdout could not be written.
    Stdout(io::Error),
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Lock(error) => write!(f, "{error}"),
            Error::Running { program, holder } => match holder {
                Some(holder) => write!(
                    f,
                    "the {} is already running on this root, as process {holder}",
                    program.word()
                ),
                None => write!(f, "the {} is already running on this root", program.word()),
            },
            Error::Executable(error) => {
                write!(f, "where this executable is could not be found: {error}")
            }
            Error::Io { path, source } => {
                write!(f, "`{}` could not be used: {source}", path.display())
            }
            Error::Spawn { path, source } => {
                write!(f, "`{}` could not be started: {source}", path.display())
            }
            Error::Wait(error) => write!(f, "the child could not be waited on: {error}"),
            Error::Died {
                program,
                status,
                log,
            } => {
                write!(
                    f,
                    "the {} exited before it held the root, {status}",
                    program.word()
                )?;
                if log.trim().is_empty() {
                    write!(f, "; its log is empty")
                } else {
                    write!(f, "; its log:\n{}", log.trim_end())
                }
            }
            Error::Stop(error) => write!(f, "{error}"),
            Error::Starting => write!(f, "the program is still starting, and cannot be stopped yet"),
            Error::Kill(error) => write!(f, "the program could not be killed: {error}"),
            Error::Stdout(error) => write!(f, "stdout could not be written: {error}"),
        }
    }
}

impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Error::Lock(error) => Some(error),
            Error::Executable(error)
            | Error::Wait(error)
            | Error::Kill(error)
            | Error::Stdout(error) => Some(error),
            Error::Io { source, .. } | Error::Spawn { source, .. } => Some(source),
            Error::Stop(error) => Some(error),
            Error::Running { .. } | Error::Died { .. } | Error::Starting => None,
        }
    }
}
