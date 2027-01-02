//! How a Diverge program is told to stop, by another on its host.
//!
//! The civilization and the provider each hold a lock file in their root
//! for as long as they run — see [`file_lock`](crate::file_lock).
//! Beside it each hears its stop: [`listen`] is the program's side, and
//! [`ask`] the stopper's. Nothing of it is on a port, so nothing of it is
//! reached from another host, or from a proxy that stands before one. The
//! rules:
//!
//! 1. **Where.** On Unix, a socket: a file beside the lock file, by the
//!    lock file's own name with `stop` for its extension. On Windows, a
//!    named pipe, by the same name and the program's process id, which the
//!    lock file holds.
//! 2. **Whoever may write to it is heard, and nobody else.** On Unix the
//!    socket is the user's alone, whose program it is. On Windows a pipe
//!    is written to by that user and the host's administrators. No word of
//!    who asks is read.
//! 3. **The lock comes first.** A program listens once it holds its root's
//!    lock, and a stopper asks only where the lock is held. So a socket
//!    that is there as a program starts is one that a program now gone
//!    left, and is removed. None is removed at a program's end: another
//!    may have started by then.
//! 4. **Before the process id.** A program listens before it writes its
//!    id to the lock file, so that one whose id can be read can be asked.
//! 5. **The exchange.** The stopper writes [`WORD`], and the program
//!    answers with it and begins to stop once the stopper has let go.
//!    Anything else is let go of with no answer, and stops nothing.
//! 6. **The answer is that the stop was heard**, not that it is done: that
//!    is the lock let go, the last thing a program does.
//! 7. **Asked again, it is answered again**: a stop is a level and not an
//!    event. A program listens until after it has let its lock go, so one
//!    whose lock is held, and whose id can be read, answers.
//!
//! Its own files are flattened into it, so everything is named through
//! this module and not through the file it lives in.

mod ask;
mod error;
mod listen;
mod name;

pub use ask::*;
pub use error::*;
pub use listen::*;

/// What a stopper writes, and what a program answers.
pub const WORD: &[u8; 4] = b"stop";
