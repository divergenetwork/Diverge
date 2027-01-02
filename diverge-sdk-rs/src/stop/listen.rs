//! The program's side: the stop heard.

use std::path::Path;
use std::time::Duration;

use interprocess::local_socket::ListenerOptions;
use interprocess::local_socket::tokio::{Listener, Stream, prelude::*};
use tokio::io::{AsyncReadExt as _, AsyncWriteExt as _};
use tokio::task::JoinSet;

use super::name::name;
use super::{Error, WORD};

/// How long is waited after a connection that could not be accepted, so
/// that a failure that lasts is not met at once again and again.
const PAUSE: Duration = Duration::from_millis(200);

/// What a program hears its stop on: see [`listen`].
pub struct Listening {
    /// The socket, or the pipe.
    listener: Listener,
}

/// Listen for the stop of this process, which holds the lock file at
/// `lock`: rules 1 to 4 of [`stop`](super). Nothing is answered until
/// [`Listening::serve`].
pub async fn listen(lock: &Path) -> Result<Listening, Error> {
    // Rule 3.
    #[cfg(unix)]
    match tokio::fs::remove_file(super::name::path(lock)).await {
        Err(error) if error.kind() != std::io::ErrorKind::NotFound => return Err(Error::Listen(error)),
        _ => {}
    }
    let name = name(lock, std::process::id()).map_err(Error::Listen)?;
    let listener = ListenerOptions::new().name(name).reclaim_name(false).create_tokio().map_err(Error::Listen)?;
    // Rule 2.
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt as _;
        tokio::fs::set_permissions(super::name::path(lock), std::fs::Permissions::from_mode(0o600)).await.map_err(Error::Listen)?;
    }
    Ok(Listening { listener })
}

impl Listening {
    /// Answer every stopper, each beside the others, and call `stop` for
    /// each that asked: rules 5 to 7 of [`stop`](super). It never
    /// returns: dropped, nothing is heard any more.
    pub async fn serve(self, stop: impl Fn()) {
        let mut asking = JoinSet::new();
        loop {
            tokio::select! {
                accepted = self.listener.accept() => match accepted {
                    Ok(stream) => {
                        asking.spawn(asked(stream));
                    }
                    Err(_) => tokio::time::sleep(PAUSE).await,
                },
                Some(asked) = asking.join_next(), if !asking.is_empty() => {
                    if matches!(asked, Ok(true)) {
                        stop();
                    }
                }
            }
        }
    }
}

/// Whether the other end of `stream` asked for the stop: rule 5 of
/// [`stop`](super). It is, once it wrote the word, whatever then becomes
/// of the answer.
async fn asked(mut stream: Stream) -> bool {
    let mut word = [0u8; WORD.len()];
    if stream.read_exact(&mut word).await.is_err() || word != *WORD {
        return false;
    }
    if stream.write_all(WORD).await.is_ok() {
        // Until it let go, which is when it has read the answer.
        let _ = stream.read(&mut word).await;
    }
    true
}
