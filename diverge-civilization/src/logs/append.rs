//! Appending one item to a log, or counting it on the latest.

use std::io::SeekFrom;
use std::path::Path;

use chrono::{DateTime, Utc};
use tokio::fs::OpenOptions;
use tokio::io::{AsyncReadExt as _, AsyncSeekExt as _, AsyncWriteExt as _};

use super::{Book, ENTRY, Entry, Error, Rewrites, repeats, tail};

/// Keep `item` in `book`'s log under `root`, and hand back the entry
/// as the wire sends it. The caller holds the log's live lock across
/// this, so that two land one after the other and the index entry
/// counts are right. The rules:
///
/// 1. **An error the same as the latest entry is counted on it**, as
///    [Repeats](diverge_sdk::civilization::agent_log::Error#repeats) states:
///    the latest entry is read, counted once more, its `latest` now,
///    and written again in its place under `rewrites` held alone; it is
///    the entry handed back. Only an error has the latest entry read.
/// 2. **Anything else is appended**, numbered one past the last and
///    stamped now: its line, then its index entry. The directory is
///    made on the first append.
/// 3. **A count is written in an order a death can be mended from**:
///    the line over the old one, then its length in the index, then
///    the log cut to the line's end. A death between them leaves the
///    latest entry naming the old length over a whole new line, which
///    [`repair`](super::repair) finds again.
///
/// The work runs in a task of its own and is waited for: a caller
/// cancelled midway leaves it done whole, never a line without its
/// index entry.
pub async fn append<B: Book>(root: &Path, book: B, rewrites: &Rewrites, item: <B::Entry as Entry>::Item) -> Result<B::Entry, Error> {
    let root = root.to_path_buf();
    let rewrites = rewrites.clone();
    match tokio::spawn(async move { written(&root, book, &rewrites, item).await }).await {
        Ok(written) => written,
        Err(error) => Err(Error::Task(error.to_string())),
    }
}

/// The append itself.
async fn written<B: Book>(root: &Path, book: B, rewrites: &Rewrites, item: <B::Entry as Entry>::Item) -> Result<B::Entry, Error> {
    let dir = book.dir(root);
    let now = Utc::now();
    // Rule 1.
    if B::Entry::error_of(&item).is_some() {
        let _alone = rewrites.write().await;
        if let Some(counted) = counted::<B::Entry>(&dir, &item, now).await? {
            return Ok(counted);
        }
    }
    // Rule 2.
    tokio::fs::create_dir_all(&dir).await.map_err(|source| Error::io(&dir, source))?;
    let log_path = dir.join("log");
    let index_path = dir.join("index");
    let mut log = OpenOptions::new()
        .create(true)
        .append(true)
        .open(&log_path)
        .await
        .map_err(|source| Error::io(&log_path, source))?;
    let mut index = OpenOptions::new()
        .create(true)
        .append(true)
        .open(&index_path)
        .await
        .map_err(|source| Error::io(&index_path, source))?;
    let offset = log.metadata().await.map_err(|source| Error::io(&log_path, source))?.len();
    let entries = index.metadata().await.map_err(|source| Error::io(&index_path, source))?.len() / ENTRY;
    let wrapper = B::Entry::wrap(entries + 1, now, item);
    let mut line = serde_json::to_vec(&wrapper).map_err(Error::Json)?;
    line.push(b'\n');
    log.write_all(&line).await.map_err(|source| Error::io(&log_path, source))?;
    log.flush().await.map_err(|source| Error::io(&log_path, source))?;
    let mut entry = [0u8; 16];
    entry[..8].copy_from_slice(&offset.to_be_bytes());
    entry[8..].copy_from_slice(&(line.len() as u64).to_be_bytes());
    index.write_all(&entry).await.map_err(|source| Error::io(&index_path, source))?;
    index.flush().await.map_err(|source| Error::io(&index_path, source))?;
    Ok(wrapper)
}

/// Rules 1 and 3: `item` counted on the latest entry of the log in
/// `dir`, kept at `now`, where that entry is the same error — the entry
/// as it now stands; `None`, and nothing written, where it is not, or
/// the log holds nothing.
async fn counted<E: Entry>(dir: &Path, item: &E::Item, now: DateTime<Utc>) -> Result<Option<E>, Error> {
    let log_path = dir.join("log");
    let index_path = dir.join("index");
    let Some(index_len) = tail::length(&index_path).await? else {
        return Ok(None);
    };
    let entries = index_len / ENTRY;
    if entries == 0 {
        return Ok(None);
    }
    let mut index = OpenOptions::new().read(true).write(true).open(&index_path).await.map_err(|source| Error::io(&index_path, source))?;
    let (offset, length) = tail::entry(&mut index, &index_path, entries).await?;
    let mut log = OpenOptions::new().read(true).write(true).open(&log_path).await.map_err(|source| Error::io(&log_path, source))?;
    log.seek(SeekFrom::Start(offset)).await.map_err(|source| Error::io(&log_path, source))?;
    let mut line = vec![0u8; usize::try_from(length).unwrap_or(0)];
    log.read_exact(&mut line).await.map_err(|source| Error::io(&log_path, source))?;
    let mut latest: E = serde_json::from_slice(&line).map_err(Error::Json)?;
    if !repeats(&latest, item) {
        return Ok(None);
    }
    latest.count(1, now);
    let mut line = serde_json::to_vec(&latest).map_err(Error::Json)?;
    line.push(b'\n');
    let length = line.len() as u64;
    // Rule 3: the line, its length, the cut.
    log.seek(SeekFrom::Start(offset)).await.map_err(|source| Error::io(&log_path, source))?;
    log.write_all(&line).await.map_err(|source| Error::io(&log_path, source))?;
    log.flush().await.map_err(|source| Error::io(&log_path, source))?;
    index.seek(SeekFrom::Start((entries - 1) * ENTRY + 8)).await.map_err(|source| Error::io(&index_path, source))?;
    index.write_all(&length.to_be_bytes()).await.map_err(|source| Error::io(&index_path, source))?;
    index.flush().await.map_err(|source| Error::io(&index_path, source))?;
    log.set_len(offset + length).await.map_err(|source| Error::io(&log_path, source))?;
    Ok(Some(latest))
}
