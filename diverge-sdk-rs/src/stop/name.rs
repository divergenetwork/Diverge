//! Where a program hears its stop: rule 1 of [`stop`](super).

use std::io;
use std::path::Path;

use interprocess::local_socket::Name;

/// The socket of the program whose lock file is at `lock`.
#[cfg(unix)]
pub(super) fn path(lock: &Path) -> std::path::PathBuf {
    lock.with_extension("stop")
}

/// Where the program whose lock file is at `lock`, and whose process id
/// is `process`, hears its stop.
#[cfg(unix)]
pub(super) fn name(lock: &Path, _process: u32) -> io::Result<Name<'static>> {
    use interprocess::local_socket::{GenericFilePath, ToFsName as _};
    path(lock).to_fs_name::<GenericFilePath>()
}

/// Where the program whose lock file is at `lock`, and whose process id
/// is `process`, hears its stop.
#[cfg(windows)]
pub(super) fn name(lock: &Path, process: u32) -> io::Result<Name<'static>> {
    use interprocess::local_socket::{GenericNamespaced, ToNsName as _};
    let program = lock.file_stem().unwrap_or_default().to_string_lossy();
    format!("diverge-{program}-{process}").to_ns_name::<GenericNamespaced>()
}
