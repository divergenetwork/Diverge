//! Whether podman is a version the provider runs with.

use super::Error;
use crate::host::tools::podman::{self, Version};

/// The podman on this host found to be the required version, or a
/// later one: what a provider that uses podman asks first, at its
/// start. The rules:
///
/// 1. **Only a provider that uses podman asks.** One that uses none
///    makes no deployer, starts no podman, and needs none installed
///    of any version.
/// 2. **Before anything else is asked of podman.** The machine's
///    subcommands and every answer read after this are the required
///    version's, so nothing is asked of a podman not yet known to be
///    one.
/// 3. **A podman that cannot be started, or that refuses the
///    question, is [`Error::Podman`].** None is installed, or it is
///    not on `PATH`.
/// 4. **An answer no version can be read from is refused**, as
///    [`Error::Unversioned`]: see [`Version::read`]. A podman that
///    does not say which it is, is not known to be a required one.
/// 5. **A version earlier than
///    [`REQUIRED`](podman::REQUIRED) is refused**, as [`Error::Old`].
///    A later one is taken, whatever it is.
/// 6. **On the hosts with a machine, there are two.** The podman on
///    the host speaks to the one inside the machine, which runs the
///    containers, and each has a version of its own. This asks the
///    host's; [`ensure_machine`] asks the machine's, by the same
///    rules, once the machine runs.
pub(super) async fn ensure() -> Result<(), Error> {
    let answer = podman::host_version().await.map_err(Error::Podman)?;
    judge(&answer, false)
}

/// The podman inside the machine found to be the required version,
/// or a later one, by the rules of [`ensure`]: asked once the machine
/// is running, and before anything else is asked through it. A
/// machine made by an earlier podman keeps the podman it was made
/// with, whatever the host's has become since.
#[cfg(not(target_os = "linux"))]
pub(super) async fn ensure_machine() -> Result<(), Error> {
    let answer = podman::machine_version().await.map_err(Error::Podman)?;
    judge(&answer, true)
}

/// Rules 4 and 5 of [`ensure`], over what podman answered: `machine`
/// says which podman it was, for the refusal.
fn judge(answer: &str, machine: bool) -> Result<(), Error> {
    match Version::read(answer) {
        Some(found) if found.meets() => Ok(()),
        Some(found) => Err(Error::Old { machine, found }),
        None => Err(Error::Unversioned {
            machine,
            answer: answer.trim().to_string(),
        }),
    }
}
