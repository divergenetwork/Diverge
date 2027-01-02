//! Stopping a program on the root.

use std::path::Path;

use diverge_sdk::{file_lock, stop};

use super::{Error, POLL, Program, say};

/// `program` on `root` stopped, and the command ended once the root's
/// lock is free.
///
/// - The root's lock is probed first — [`file_lock::try_exclusive`]
///   — and a lock nobody holds means no program is running on the
///   root: `<word> is not running` is printed and the command ends
///   well, since what was asked for is so.
/// - Else the program is asked to stop — see
///   [`stop::ask`](diverge_sdk::stop::ask) — and its answer is the
///   accept. A program that holds its lock but is still starting hears
///   nothing yet: that is reported rather than waited for. One that let
///   its lock go meanwhile, stopped by another, is stopped.
/// - Then, every 200 ms, the lock is probed until it is free. The
///   program lets its lock go last, after the whole of its teardown
///   — for the civilization, every run stopped, every dial ended and the
///   Postgres it started shut down; for the provider, every session
///   closed, every container swept — so the lock free is
///   the completion, and `stopped <word>` is printed on it. The
///   program's own document is never consulted: the civilization stops the
///   Postgres it started, and the CLI need not know it had one.
pub async fn stop(root: &Path, program: Program) -> Result<(), Error> {
    let lock = program.lock(root);
    let probe = file_lock::try_exclusive(&lock).await.map_err(Error::Lock)?;
    if probe.is_some() {
        drop(probe);
        return say(&format!("{} is not running", program.word())).await;
    }
    let mut asked = stop::ask(&lock).await;
    loop {
        let probe = file_lock::try_exclusive(&lock).await.map_err(Error::Lock)?;
        if probe.is_some() {
            drop(probe);
            return say(&format!("stopped {}", program.word())).await;
        }
        if let Err(error) = std::mem::replace(&mut asked, Ok(())) {
            return Err(Error::Stop(error));
        }
        tokio::time::sleep(POLL).await;
    }
}
