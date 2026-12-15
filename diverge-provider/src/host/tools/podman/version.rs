//! Which podman this is, and which the provider requires.

use std::fmt;

#[cfg(not(target_os = "linux"))]
use super::command;
use super::command::program;
use crate::host::tools::{Error, capture};

/// A version of podman: its three numbers, compared in that order.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Version {
    /// The first number.
    pub major: u64,
    /// The second.
    pub minor: u64,
    /// The third.
    pub patch: u64,
}

/// The oldest podman the provider runs with: this one and every later
/// one is taken, and every earlier one refused. Everything the
/// provider asks of podman — its machine subcommands, its
/// connections, what its listings and inspections answer — is
/// written against this version's, and is not known to hold on an
/// earlier one.
pub const REQUIRED: Version = Version { major: 6, minor: 0, patch: 0 };

impl Version {
    /// The version in what podman answered, or `None` where it holds
    /// none. The rules:
    ///
    /// 1. **The last word of the first line.** `podman --version`
    ///    answers `podman version 6.1.4`, and a format that asks for
    ///    the version alone answers `6.1.4`: in both, the version is
    ///    the last run of characters with no space in it, on the
    ///    first line that has one.
    /// 2. **Three numbers, split by `.`.** The major, the minor and
    ///    the patch, the first two written in digits and nothing
    ///    else. A word with fewer than three is no version.
    /// 3. **What follows the patch's digits is not read.** `6.0.0-dev`
    ///    and `6.0.0-rc2` are `6.0.0`: a build of a version is taken
    ///    as that version.
    /// 4. **Anything else is no version.** Nothing is guessed at: an
    ///    answer that does not read as rules 1 to 3 say comes from a
    ///    podman that does not answer as a required one does, or
    ///    from a program that is not podman.
    pub fn read(answer: &str) -> Option<Version> {
        // Rule 1.
        let word = answer.lines().find_map(|line| line.split_whitespace().last())?;
        // Rule 2.
        let mut parts = word.splitn(3, '.');
        let major = number(parts.next()?)?;
        let minor = number(parts.next()?)?;
        // Rule 3.
        let patch = parts.next()?;
        let digits = patch.find(|character: char| !character.is_ascii_digit()).unwrap_or(patch.len());
        let patch = number(&patch[..digits])?;
        Some(Version { major, minor, patch })
    }

    /// Whether this is [`REQUIRED`] or a later one.
    pub fn meets(self) -> bool {
        self >= REQUIRED
    }
}

/// A number written in digits and nothing else: no sign, no space,
/// and not empty.
fn number(part: &str) -> Option<u64> {
    if part.is_empty() || !part.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    part.parse().ok()
}

impl fmt::Display for Version {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{}.{}", self.major, self.minor, self.patch)
    }
}

/// What the podman on `PATH` says it is: `podman --version`, its
/// answer whole. Asked of the program alone, with no storage and no
/// connection named, since it is answered by the program on this
/// host and by nothing it keeps or reaches: on the hosts with a
/// machine it is answered whether or not there is one.
pub async fn host_version() -> Result<String, Error> {
    let mut command = program();
    command.arg("--version");
    capture("podman", command).await
}

/// What the podman inside the machine says it is, on the hosts with
/// one: `podman version --format {{.Server.Version}}`, its answer
/// whole, asked over the machine's connection. The machine must be
/// running. The podman on the host only speaks to this one, which is
/// the one that runs the containers and holds the images.
#[cfg(not(target_os = "linux"))]
pub async fn machine_version() -> Result<String, Error> {
    capture("podman", command(["version", "--format", "{{.Server.Version}}"])).await
}
