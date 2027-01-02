//! The stopper's side: the stop asked for.

use std::path::Path;

use interprocess::local_socket::tokio::{Stream, prelude::*};
use tokio::io::{AsyncReadExt as _, AsyncWriteExt as _};

use super::name::name;
use super::{Error, WORD};
use crate::file_lock;

/// Ask the program that holds the lock file at `lock` to stop, and return
/// once it has heard: rules 5 and 6 of [`stop`](super). The caller has
/// found the lock held, and waits for it to be let go, which is the
/// program gone. One whose id is not in the lock file yet is
/// [`Error::Starting`], reported and not waited for.
pub async fn ask(lock: &Path) -> Result<(), Error> {
    let holder = file_lock::holder(lock).await.map_err(Error::Lock)?;
    let process = holder.and_then(|holder| holder.parse::<u32>().ok()).ok_or(Error::Starting)?;
    let name = name(lock, process).map_err(Error::Connect)?;
    let mut stream = Stream::connect(name).await.map_err(Error::Connect)?;
    stream.write_all(WORD).await.map_err(Error::Exchange)?;
    let mut answer = [0u8; WORD.len()];
    stream.read_exact(&mut answer).await.map_err(Error::Exchange)?;
    if answer == *WORD { Ok(()) } else { Err(Error::Answer) }
}
