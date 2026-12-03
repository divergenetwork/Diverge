//! A web address, opened in the person's own browser.
//!
//! An agent's or a tool's words may hold a link to a web page. The
//! viewer's page never goes there itself (`src/sheet/markdown.ts`,
//! rule 3); pressed, such a link is handed here, and the system's
//! default browser opens it.
//!
//! The rules:
//!
//! 1. Only an address that begins `http://` or `https://`, in any
//!    case, is opened. Any other is refused: nothing here runs a file
//!    or another program's scheme.
//! 2. An address holding a control character or a space is refused.
//! 3. An address longer than [`MOST`] bytes is refused.
//! 4. The answer is whether the browser was asked: `false` for a
//!    refusal, and for a system that has no browser to ask.

/// The longest address opened, in bytes (rule 3).
const MOST: usize = 8192;

/// Rules 1 to 4: `url` opened in the default browser.
#[tauri::command(async)]
pub fn browser_open(url: String) -> bool {
    let lower = url.to_ascii_lowercase();
    // Rule 1.
    if !(lower.starts_with("http://") || lower.starts_with("https://")) {
        return false;
    }
    // Rules 2 and 3.
    if url.len() > MOST || url.chars().any(|c| c.is_control() || c == ' ') {
        return false;
    }
    webbrowser::open(&url).is_ok()
}
