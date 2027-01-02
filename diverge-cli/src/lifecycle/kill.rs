//! Killing the program that holds a lock file.

use std::io;
use std::path::Path;

use diverge_sdk::file_lock;

use super::Error;

/// Kill the process that holds the lock file at `lock`. The lock let go is
/// the process gone, and is the caller's to wait for: the operating system
/// lets it go with the process.
///
/// A lock file goes on naming a program that is gone, and the system may
/// have given its id to another process since. So, the rules:
///
/// 1. The id is the one in the lock file. None there is a program that is
///    still starting, [`Error::Starting`]: whoever takes the lock clears
///    the id an earlier holder left, and writes its own once it is up.
/// 2. An id no single process can have is [`Error::Starting`] too, and is
///    never given to the system, to which `0` or a negative id is a whole
///    group of processes.
/// 3. The process is found first — on Windows opened, which keeps its id
///    from being another's for as long as it is open — and the lock file
///    asked again after. A lock that is free by then is a program that is
///    gone, and nothing is killed; one that names another id, or none, is
///    [`Error::Starting`], and nothing is killed.
/// 4. A process that is ending already is as good as killed.
pub async fn kill(lock: &Path) -> Result<(), Error> {
    // Rules 1 and 2.
    let id = id(lock).await?.ok_or(Error::Starting)?;
    // Rule 3.
    let process = platform::Process::find(id).map_err(Error::Kill)?.ok_or(Error::Starting)?;
    if file_lock::try_exclusive(lock).await.map_err(Error::Lock)?.is_some() {
        return Ok(());
    }
    if self::id(lock).await? != Some(id) {
        return Err(Error::Starting);
    }
    // Rule 4.
    process.kill().map_err(Error::Kill)
}

/// The process id in the lock file at `lock`, where it holds one a process
/// can have: rules 1 and 2 of [`kill`].
async fn id(lock: &Path) -> Result<Option<u32>, Error> {
    let holder = file_lock::holder(lock).await.map_err(Error::Lock)?;
    Ok(holder.and_then(|holder| holder.parse::<u32>().ok()).filter(|id| *id != 0 && i32::try_from(*id).is_ok()))
}

/// Linux and macOS: `kill`, with `SIGKILL`.
#[cfg(unix)]
mod platform {
    use super::io;

    /// A process, by its id.
    pub(super) struct Process(libc::pid_t);

    impl Process {
        /// The process `id` names, or `None` where there is none.
        pub(super) fn find(id: u32) -> io::Result<Option<Self>> {
            let id = libc::pid_t::try_from(id).map_err(io::Error::other)?;
            // No signal is sent: only whether one could be.
            match signal(id, 0) {
                Err(error) if error.raw_os_error() == Some(libc::ESRCH) => Ok(None),
                found => found.map(|()| Some(Process(id))),
            }
        }

        /// Killed. One that is gone by now is no error.
        pub(super) fn kill(self) -> io::Result<()> {
            match signal(self.0, libc::SIGKILL) {
                Err(error) if error.raw_os_error() == Some(libc::ESRCH) => Ok(()),
                sent => sent,
            }
        }
    }

    /// `signal` sent to the process `id`.
    fn signal(id: libc::pid_t, signal: libc::c_int) -> io::Result<()> {
        // SAFETY: `kill` takes no pointer.
        if unsafe { libc::kill(id, signal) } == 0 { Ok(()) } else { Err(io::Error::last_os_error()) }
    }
}

/// Windows: `TerminateProcess`.
#[cfg(windows)]
mod platform {
    use std::os::windows::io::{AsRawHandle as _, FromRawHandle as _, OwnedHandle};

    use windows_sys::Win32::Foundation::{ERROR_ACCESS_DENIED, ERROR_INVALID_PARAMETER};
    use windows_sys::Win32::System::Threading::{OpenProcess, PROCESS_TERMINATE, TerminateProcess};

    use super::io;

    /// A process, open: its id is no other's until this is dropped.
    pub(super) struct Process(OwnedHandle);

    impl Process {
        /// The process `id` names, or `None` where there is none.
        pub(super) fn find(id: u32) -> io::Result<Option<Self>> {
            // SAFETY: no pointer is given, and the handle is not inherited.
            let handle = unsafe { OpenProcess(PROCESS_TERMINATE, 0, id) };
            if handle.is_null() {
                let error = io::Error::last_os_error();
                return if error.raw_os_error() == Some(ERROR_INVALID_PARAMETER as i32) { Ok(None) } else { Err(error) };
            }
            // SAFETY: a handle just opened, and nobody else's.
            Ok(Some(Process(unsafe { OwnedHandle::from_raw_handle(handle as _) })))
        }

        /// Killed. The handle was opened with the right to, so a refusal
        /// is a process that is ending already, and no error.
        pub(super) fn kill(self) -> io::Result<()> {
            // SAFETY: a live handle, opened to terminate by.
            if unsafe { TerminateProcess(self.0.as_raw_handle() as _, 1) } != 0 {
                return Ok(());
            }
            let error = io::Error::last_os_error();
            if error.raw_os_error() == Some(ERROR_ACCESS_DENIED as i32) { Ok(()) } else { Err(error) }
        }
    }
}
