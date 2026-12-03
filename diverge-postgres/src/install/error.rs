//! Why the binaries could not be had.

use std::fmt;
use std::io;
use std::path::PathBuf;

use diverge_sdk::file_lock;

/// What [`ensure`](super::ensure) fails with.
#[derive(Debug)]
pub enum Error {
    /// A directory or a file under `bin/` could not be made, renamed
    /// or written.
    Io {
        /// What could not be.
        path: PathBuf,
        /// Why.
        source: io::Error,
    },
    /// The install lock could not be taken.
    Lock(file_lock::Error),
    /// The archive could not be extracted, or the `initdb` that proves
    /// an extraction failed, every time it was tried.
    Extract(postgresql_embedded::Error),
    /// The archive baked into this program is not the version it was
    /// built to carry: the build's pin did not reach the archive.
    /// Nothing was extracted and nothing was started.
    Baked {
        /// The version the archive is.
        found: String,
    },
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Io { path, source } => write!(f, "`{}` could not be used: {source}", path.display()),
            Error::Lock(error) => write!(f, "the install lock could not be taken: {error}"),
            Error::Extract(error) => write!(f, "the Postgres binaries could not be extracted: {error}"),
            Error::Baked { found } => write!(
                f,
                "this program was built to carry PostgreSQL {} and carries {found}: its build directory kept an archive baked in before the version was pinned, and it starts nothing. Build it again after `cargo clean -p postgresql_embedded -p postgresql_archive`",
                crate::POSTGRESQL
            ),
        }
    }
}

impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Error::Io { source, .. } => Some(source),
            Error::Lock(error) => Some(error),
            Error::Extract(error) => Some(error),
            Error::Baked { .. } => None,
        }
    }
}
