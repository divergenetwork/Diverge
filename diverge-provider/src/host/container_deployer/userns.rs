//! The user namespace every container has of its own, and the ids it
//! is mapped to.
//!
//! The rules:
//!
//! 1. **Every container has a user namespace of its own**: it is run
//!    with [`USERNS`], for which podman gives it a range of the
//!    host's ids that no other container of the store has. Root in a
//!    container is an id on the host that owns nothing outside it.
//! 2. **A range is 65536 ids.** Podman otherwise estimates one from
//!    the image, as few as 1024, and an image with a file or a user of
//!    a higher id would not run.
//! 3. **The ranges come from `containers`**, a name podman looks up in
//!    `/etc/subuid` and `/etc/subgid`: an entry of it in each, or no
//!    container runs.
//! 4. **In a machine the entries are made**, where they are not there:
//!    the machine is the provider's own. [`ensure`] there does it.
//! 5. **On Linux they are required, and not made**: the two files are
//!    the host's, and which ids are free is its administrator's to
//!    say. [`ensure`] there refuses with the entry to add.
//!
//! Only a provider that runs containers needs any of it: an image's
//! file is read out of a container that is never started, which has no
//! namespace of its own.

use super::Error;
#[cfg(not(target_os = "linux"))]
use crate::host::tools::podman;

/// What `podman run` is told: a namespace of the container's own, of
/// 65536 ids.
pub(super) const USERNS: &str = "auto:size=65536";

/// How many ids a container is given: every id of 16 bits.
#[cfg(target_os = "linux")]
const IDS: u64 = 65536;

/// Whose ids podman, run as root, gives containers.
#[cfg(target_os = "linux")]
const OWNER: &str = "containers";

/// Both files hold enough ids of [`OWNER`]'s for one container at
/// least, or [`Error::Ids`] names the one that does not. A file that
/// is not there holds none.
#[cfg(target_os = "linux")]
pub(super) async fn ensure() -> Result<(), Error> {
    for file in ["/etc/subuid", "/etc/subgid"] {
        let entries = match tokio::fs::read_to_string(file).await {
            Ok(entries) => entries,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => String::new(),
            Err(error) => return Err(Error::Io(error)),
        };
        if !entries.lines().any(suffices) {
            return Err(Error::Ids(file));
        }
    }
    Ok(())
}

/// Whether a line, `<name>:<first id>:<count>`, gives [`OWNER`] at
/// least [`IDS`] ids.
#[cfg(target_os = "linux")]
fn suffices(line: &str) -> bool {
    let mut fields = line.trim().split(':');
    fields.next() == Some(OWNER)
        && fields.next().is_some_and(|first| first.parse::<u64>().is_ok())
        && fields.next().and_then(|count| count.parse::<u64>().ok()).is_some_and(|count| count >= IDS)
}

/// The entry of `containers` added to each file of the running
/// machine that has none: the upper half of the ids there are, which
/// is what podman's manual gives. It is one argument, since `ssh`
/// joins what it is given and the machine's shell reads it again.
#[cfg(not(target_os = "linux"))]
pub(super) async fn ensure() -> Result<(), Error> {
    const ADD: &str = "sudo sh -c 'for file in /etc/subuid /etc/subgid; do \
        grep -qs ^containers: $file || echo containers:2147483647:2147483648 >> $file || exit 1; \
        done'";
    podman::podman(["machine", "ssh", podman::MACHINE, "--", ADD])
        .await
        .map_err(Error::Podman)?
        .require("podman", |status| status.success())
        .map_err(Error::Podman)
}
