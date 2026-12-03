//! A cluster is opened only by the major version that made it.

use std::io;
use std::path::Path;

use super::{DATA, Error, READY};

/// Refuse a cluster another major version of PostgreSQL made.
///
/// The rules:
///
/// 1. **A cluster says what made it.** `<dir>/data/PG_VERSION` holds
///    the major version of the `initdb` that made the cluster: `18`.
/// 2. **This program carries one version**, [`POSTGRESQL`](crate::POSTGRESQL),
///    and its major is the text before its first `.`.
/// 3. **The two are the same, or nothing is touched.** A cluster of
///    another major is [`Error::Version`], returned before the
///    postmaster the last start left is stopped and before one is
///    started: a postmaster of the wrong major would only exit, with
///    nothing to say why, and the cluster is as it was.
/// 4. **No cluster yet is no refusal.** Where `<dir>/data.ready` is
///    absent there is no cluster — [`init`](super::init) makes one,
///    of this program's version — and nothing is read.
/// 5. **A cluster that does not say** — no `PG_VERSION`, or one that
///    cannot be read — is refused as rule 3 refuses: it is not
///    opened on a guess.
pub async fn same_major(dir: &Path) -> Result<(), Error> {
    // Rule 4.
    if !tokio::fs::try_exists(dir.join(READY)).await.unwrap_or(false) {
        return Ok(());
    }
    let path = dir.join(DATA).join("PG_VERSION");
    // Rules 1 and 5.
    let cluster = match tokio::fs::read_to_string(&path).await {
        Ok(text) => text.trim().to_string(),
        Err(error) if error.kind() == io::ErrorKind::NotFound => String::new(),
        Err(source) => return Err(Error::Io { path, source }),
    };
    // Rule 2.
    let bundled = crate::POSTGRESQL.split('.').next().unwrap_or_default();
    // Rule 3.
    if cluster != bundled {
        return Err(Error::Version { data: dir.join(DATA), cluster });
    }
    Ok(())
}
