//! The `civilization`, `provider` and `viewer` commands: the program on
//! this host started, or stopped. The viewer is started and stopped
//! as the other two are, with the civilization and the account its start
//! names handed on to it.
//!
//! `diverge civilization start|stop`, `diverge provider start|stop`: the
//! [`Program`] is the civilization's or the provider's own binary beside
//! this one, and the root is the CLI's, handed to the program as
//! `--config <root>` so that both run on the one root this command
//! found.
//!
//! - [`start`] spawns the program detached — its stdin nothing, its
//!   stdout and stderr the program's log in the root — and ends once
//!   the program is up — it holds the root's lock, with its process id
//!   written in it, which it writes once its ports are bound — polling the lock file every 200 ms, since the programs
//!   announce nothing of their own. A root already held is refused
//!   with the holder's id; a program that exits first is reported
//!   with its log.
//! - [`stop`] asks the civilization or the provider to stop, beside its
//!   lock file — see the SDK's [`stop`](diverge_sdk::stop) — and kills
//!   the viewer, which has nothing to take down: see [`kill`]. It ends
//!   once the root's lock is free, polling it every 200 ms: the lock let
//!   go is the completion, the whole of the program's teardown. No
//!   program's settings are consulted.
//!
//! Neither command takes an account or an identity: whoever may write to
//! what the program listens on is heard, whoever may end the viewer's
//! process ends it, and the lock file is the operating system's. [`Error`] is why either could not be.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

use std::path::Path;
use std::time::Duration;

use crate::arguments::Lifecycle;

mod beside;
mod error;
mod kill;
mod program;
mod say;
mod start;
mod stop;

pub use beside::*;
pub use error::*;
pub use kill::*;
pub use program::*;
pub use say::*;
pub use start::*;
pub use stop::*;

/// How often the lock file is asked, by a start for the program to
/// hold it and by a stop for the program to let it go.
pub const POLL: Duration = Duration::from_millis(200);

/// Do `action` to `program` on `root`: see [`start`] and [`stop`].
pub async fn run(root: &Path, program: Program, action: Lifecycle) -> Result<(), Error> {
    match action {
        Lifecycle::Start => start(root, program, &[]).await,
        Lifecycle::Stop => stop(root, program).await,
    }
}
