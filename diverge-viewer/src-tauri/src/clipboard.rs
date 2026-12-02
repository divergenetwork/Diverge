//! The person's clipboard, read for a frontend that asked for it.
//!
//! A frontend's frame may write to the clipboard and may not read it:
//! the web gives a frame no dependable way to. So the app reads it, and
//! the page tells the frame (`src/sheet/frontend.ts`, rule 6). A remote
//! desktop in a frame needs this for a paste the person makes from a
//! menu inside it, where no keystroke hands the text over.
//!
//! The rules:
//!
//! 1. Text only. A clipboard holding an image, files or nothing is no
//!    text, and `None`.
//! 2. Text longer than [`MOST`] bytes is `None`: it is not cut.
//! 3. A read that fails is `None`, and says nothing.
//! 4. Nothing is kept: each call reads the clipboard as it is then.

/// The longest text told to a frontend, in bytes (rule 2).
const MOST: usize = 1024 * 1024;

/// Rules 1 to 4: the clipboard's text, as it is now.
#[tauri::command]
pub fn clipboard_text() -> Option<String> {
    let text = arboard::Clipboard::new().ok()?.get_text().ok()?;
    (text.len() <= MOST).then_some(text)
}
