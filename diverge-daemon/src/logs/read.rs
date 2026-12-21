//! Reading a log: its length, and a span of it.

use std::io::SeekFrom;
use std::path::Path;

use tokio::fs::File;
use tokio::io::{AsyncReadExt as _, AsyncSeekExt as _};

use chrono::{DateTime, Utc};

use super::{Book, ENTRY, Entry as _, Error, Rewrites};

/// How many items the walk of [`last`] reads at a time.
const CHUNK: u64 = 64;

/// How many items `book`'s log holds: the `logs_index` of its
/// latest, `0` for a log never appended to.
pub async fn count<B: Book>(root: &Path, book: B) -> Result<u64, Error> {
    let index_path = book.dir(root).join("index");
    match tokio::fs::metadata(&index_path).await {
        Ok(meta) => Ok(meta.len() / ENTRY),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(0),
        Err(source) => Err(Error::io(&index_path, source)),
    }
}

/// The items numbered `from` through `to`, inclusive, in order —
/// clipped to the log, so a span past its end is what there is, and
/// an empty span is nothing — read with the log's `rewrites` shared,
/// so that no line is read while a count writes it.
pub async fn read<B: Book>(root: &Path, book: B, rewrites: &Rewrites, from: u64, to: u64) -> Result<Vec<B::Entry>, Error> {
    let _shared = rewrites.read().await;
    let count = count(root, book).await?;
    span(root, book, from, to, count).await
}

/// What a watch reads at one wake, under one shared hold of the log's
/// `rewrites`: the log's length; the entry numbered `again`, where
/// there is one, read again; and the items numbered `from` through
/// `to`, clipped as [`read`] clips them. No count falls between the
/// three, so an entry read again with any entry after it is as it will
/// stay: see [`Again`].
pub async fn watched<B: Book>(root: &Path, book: B, rewrites: &Rewrites, again: Option<u64>, from: u64, to: u64) -> Result<Watched<B::Entry>, Error> {
    let _shared = rewrites.read().await;
    let length = count(root, book).await?;
    let again = match again {
        Some(index) => span(root, book, index, index, length).await?.pop(),
        None => None,
    };
    let items = span(root, book, from, to, length).await?;
    Ok(Watched { length, again, items })
}

/// One wake's read: see [`watched`].
#[derive(Debug)]
pub struct Watched<E> {
    /// How many items the log held.
    pub length: u64,
    /// The entry read again.
    pub again: Option<E>,
    /// The items of the span.
    pub items: Vec<E>,
}

/// The items numbered `from` through `to` of a log `count` long, as
/// [`read`] reads them, under whatever its caller holds.
async fn span<B: Book>(root: &Path, book: B, from: u64, to: u64, count: u64) -> Result<Vec<B::Entry>, Error> {
    let from = from.max(1);
    let to = to.min(count);
    if from > to {
        return Ok(Vec::new());
    }
    let dir = book.dir(root);
    let index_path = dir.join("index");
    let log_path = dir.join("log");
    let mut index = File::open(&index_path).await.map_err(|source| Error::io(&index_path, source))?;
    index
        .seek(SeekFrom::Start((from - 1) * ENTRY))
        .await
        .map_err(|source| Error::io(&index_path, source))?;
    let entries = usize::try_from(to - from + 1).unwrap_or(usize::MAX);
    let mut raw = vec![0u8; entries * 16];
    index.read_exact(&mut raw).await.map_err(|source| Error::io(&index_path, source))?;
    let mut log = File::open(&log_path).await.map_err(|source| Error::io(&log_path, source))?;
    let mut items = Vec::with_capacity(entries);
    for entry in raw.chunks_exact(16) {
        let offset = u64::from_be_bytes(entry[..8].try_into().unwrap_or([0; 8]));
        let length = u64::from_be_bytes(entry[8..].try_into().unwrap_or([0; 8]));
        log.seek(SeekFrom::Start(offset)).await.map_err(|source| Error::io(&log_path, source))?;
        let mut line = vec![0u8; usize::try_from(length).unwrap_or(0)];
        log.read_exact(&mut line).await.map_err(|source| Error::io(&log_path, source))?;
        items.push(serde_json::from_slice(&line).map_err(Error::Json)?);
    }
    Ok(items)
}

/// Where a read of the last `last` items begins: the `logs_index` of
/// the `last`-th item `keep` lets through, counted backwards from
/// `to`, among those numbered `from` through `to`. The rules:
///
/// 1. **Backwards, a chunk at a time**, from `to` — which the caller
///    has clipped to the log — reading each with [`read`], so nothing
///    older than what is asked for is read.
/// 2. **Found, it is the answer**: the index of the `last`-th item
///    let through.
/// 3. **Not found**, the walk ends at `from`, at the log's first
///    item, or at the first item kept before `created_from` — every
///    older one is before it too, the times only going up. The answer
///    is then the oldest item let through, so a read from it sends
///    every one there is.
/// 4. **None let through**, and a `last` of `0`: one past `to`. A read
///    from there sends nothing of what was walked.
pub async fn last<B: Book>(
    root: &Path,
    book: B,
    rewrites: &Rewrites,
    from: u64,
    to: u64,
    last: u64,
    created_from: Option<DateTime<Utc>>,
    keep: &impl Fn(&B::Entry) -> bool,
) -> Result<u64, Error> {
    let from = from.max(1);
    // Rule 4.
    let mut start = to + 1;
    if last == 0 {
        return Ok(start);
    }
    let mut found = 0u64;
    let mut high = to;
    // Rule 1.
    while high >= from {
        let low = high.saturating_sub(CHUNK - 1).max(from);
        let items = read(root, book, rewrites, low, high).await?;
        let mut index = low + u64::try_from(items.len()).unwrap_or(0);
        for item in items.iter().rev() {
            index -= 1;
            // Rule 3.
            if created_from.is_some_and(|bound| item.created() < bound) {
                return Ok(start);
            }
            if keep(item) {
                found += 1;
                start = index;
                // Rule 2.
                if found >= last {
                    return Ok(start);
                }
            }
        }
        if low == from {
            break;
        }
        high = low - 1;
    }
    // Rule 3.
    Ok(start)
}
