//! What a command prints.

use tokio::io::AsyncWriteExt as _;

use super::Error;

/// Each value as one line of compact JSON on stdout.
pub(super) async fn print(lines: &[serde_json::Value]) -> Result<(), Error> {
    let mut stdout = tokio::io::stdout();
    for line in lines {
        let mut text = line.to_string().into_bytes();
        text.push(b'\n');
        stdout.write_all(&text).await.map_err(Error::Stdout)?;
    }
    stdout.flush().await.map_err(Error::Stdout)
}

/// `text` as one line on stdout, with nothing around it: what a
/// command prints that is read whole by a shell's `$(…)` — a token —
/// and is no JSON.
pub(super) async fn bare(text: &str) -> Result<(), Error> {
    let mut stdout = tokio::io::stdout();
    stdout.write_all(text.as_bytes()).await.map_err(Error::Stdout)?;
    stdout.write_all(b"\n").await.map_err(Error::Stdout)?;
    stdout.flush().await.map_err(Error::Stdout)
}
