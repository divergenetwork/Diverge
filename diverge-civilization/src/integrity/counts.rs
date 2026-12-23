//! Rule 3: the logs written before errors were counted brought
//! forward.
//!
//! A civilization before 1.0.8 kept an error as an item of its own each time
//! it met it, with no `count` and no `latest`. This civilization reads a
//! log's lines strictly, so one such line would fail every read of the
//! log; and a log can hold thousands of the same error in a row, which
//! this civilization would have kept as one. This step gives every error
//! item its count and its latest, and counts each run of the same
//! error on its first, as [Repeats](diverge_sdk::civilization::agent_log::Error#repeats)
//! states. It exists for logs written before 1.0.8.
//!
//! # Once, for the whole civilization
//!
//! 1. **The pass is done once.** When it has gone over every agent's
//!    and every tool's log folder, the marker `.errors-counted` is made
//!    in the civilization's logs directory. A start that finds it skips the
//!    step whole, at the cost of looking for that one file: no folder
//!    is walked for it and no file read.
//! 2. **The marker is made last.** A civilization that dies during the pass
//!    finds no marker at its next start and does the pass again, which
//!    each folder's rules make safe to redo.
//!
//! # For one log folder, in order
//!
//! 1. **A commit cut short is finished, and a rewrite cut short is
//!    thrown away**, by the rules of the 1.0.2 pass, whose files and
//!    marker this one shares: see [`upgrade`](super::upgrade).
//! 2. **Detect, by bytes.** `log` is read in large chunks and searched
//!    for `"type":"error"`, the compact form serde writes it in. A log
//!    where it does not occur is left untouched, at the cost of one
//!    read and no write.
//! 3. **Rewrite, in one pass.** `log` is streamed line by line into
//!    `log.next`. A line holding the bytes of rule 2 is parsed, and is
//!    an error line when it is a JSON object whose `type` is `error`
//!    (a text, or a tool call's arguments, could hold the bytes):
//!    - it is given `count` `1` where it has none, and `latest` its own
//!      `created` where it has none, and is written as
//!      [`append`](crate::logs::append) writes an entry;
//!    - in an agent's log, an error line the same as the line before
//!      it — an error line too, the same `error` member for member —
//!      is counted on that one, its `count` added and its `latest`
//!      taken, and left out.
//!
//!    Every other line is kept, in order, numbered by `logs_index` from
//!    `1` up, as the 1.0.2 pass numbers what it keeps: copied byte for
//!    byte before the first line left out, its number rewritten after.
//!    `index.next` is built beside it, as `append` builds an index. A
//!    last piece of `log` that no newline ends is the torn end of an
//!    append and is left out, as [`repair`](crate::logs::repair) would
//!    cut it. A log where no line was given a count and none was left
//!    out has its `.next` files removed and is left untouched.
//! 4. **A tool's log has nothing counted.** A civilization before this one
//!    never kept two errors in a row in it — each ended the run, and
//!    the run's `undeployed` followed it — so its error lines are given
//!    their count and latest, and no line is left out or renumbered.
//!    Its items name one another's `logs_index` — an answer names its
//!    call — which renumbering would break; an agent's never do.
//! 5. **Commit**, as the 1.0.2 pass commits: both `.next` files synced
//!    whole, the marker made, `log.next` renamed over `log`,
//!    `index.next` over `index`, the marker removed.
//!
//! A file that cannot be read, written, renamed or removed, or an
//! error line that is no entry once given its count, fails the start
//! as any integrity failure does, the error naming the file.

use std::io;
use std::path::Path;

use serde_json::Value;
use tokio::fs::File;
use tokio::io::{AsyncBufReadExt as _, AsyncReadExt as _, AsyncWriteExt as _, BufReader, BufWriter};

use super::Error;
use super::upgrade::{CHUNK, MARKER, commit, exists, remove, renumber};
use crate::logs::{self, Entry};

/// The bytes an error item's `type` is written as.
const ERROR: &[u8] = br#""type":"error""#;

/// The marker of the whole pass, in the civilization's logs directory.
const DONE: &str = ".errors-counted";

/// Whether the pass is done already: the marker of the whole pass,
/// under the civilization's logs directory `logs`, is there.
pub async fn errors_counted(logs: &Path) -> Result<bool, Error> {
    exists(&logs.join(DONE)).await
}

/// The pass marked done, under the civilization's logs directory `logs`:
/// the whole-pass rule 2, made last.
pub async fn mark_errors_counted(logs: &Path) -> Result<(), Error> {
    tokio::fs::create_dir_all(logs).await.map_err(|source| Error::Folder { path: logs.to_path_buf(), source })?;
    let done = logs.join(DONE);
    let made = File::create(&done).await.map_err(|source| logs::Error::io(&done, source))?;
    made.sync_all().await.map_err(|source| logs::Error::io(&done, source))?;
    Ok(())
}

/// The log folder `dir`, whose entries are `E`, brought forward by the
/// folder's rules of this module: an agent's where `collapse`, which
/// counts runs of the same error, a tool's where not.
pub async fn count_errors<E: Entry>(dir: &Path, collapse: bool) -> Result<(), Error> {
    let log_path = dir.join("log");
    let index_path = dir.join("index");
    let log_next = dir.join("log.next");
    let index_next = dir.join("index.next");
    let marker = dir.join(MARKER);
    // Rule 1.
    if exists(&marker).await? {
        commit(&log_next, &log_path, &index_next, &index_path, &marker).await?;
    } else {
        remove(&log_next).await?;
        remove(&index_next).await?;
    }
    // Rule 2.
    if !holds(&log_path).await? {
        return Ok(());
    }
    // Rules 3 and 4.
    if !rewrite::<E>(&log_path, &log_next, &index_next, collapse).await? {
        remove(&log_next).await?;
        remove(&index_next).await?;
        return Ok(());
    }
    // Rule 5.
    let made = File::create(&marker).await.map_err(|source| logs::Error::io(&marker, source))?;
    made.sync_all().await.map_err(|source| logs::Error::io(&marker, source))?;
    drop(made);
    commit(&log_next, &log_path, &index_next, &index_path, &marker).await
}

/// Rule 2: whether the bytes of an error item's `type` occur in
/// `log_path`, read a chunk at a time, each chunk searched with the end
/// of the one before so an occurrence across the two is found. No
/// `log` holds none.
async fn holds(log_path: &Path) -> Result<bool, Error> {
    let mut file = match File::open(log_path).await {
        Ok(file) => file,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(false),
        Err(source) => return Err(logs::Error::io(log_path, source).into()),
    };
    let carry = ERROR.len() - 1;
    let mut buffer = vec![0u8; CHUNK + carry];
    let mut kept = 0;
    loop {
        let read = file.read(&mut buffer[kept..]).await.map_err(|source| logs::Error::io(log_path, source))?;
        if read == 0 {
            return Ok(false);
        }
        let filled = kept + read;
        if contains(&buffer[..filled]) {
            return Ok(true);
        }
        kept = carry.min(filled);
        buffer.copy_within(filled - kept..filled, 0);
    }
}

/// Whether `bytes` hold the bytes of an error item's `type`.
fn contains(bytes: &[u8]) -> bool {
    bytes.windows(ERROR.len()).any(|window| window == ERROR)
}

/// Rule 3: the newline-ended `line`, numbered `logs_index`, as an entry
/// with its count and latest, where it is an error line; whether it
/// lacked either. `None` for any other line.
fn error_line<E: Entry>(line: &[u8], logs_index: u64) -> Result<Option<(E, bool)>, String> {
    let mut value: Value = serde_json::from_slice(line).map_err(|error| error.to_string())?;
    let Some(object) = value.as_object_mut() else {
        return Ok(None);
    };
    if object.get("type").and_then(Value::as_str) != Some("error") {
        return Ok(None);
    }
    let mut lacked = false;
    if !object.contains_key("count") {
        object.insert("count".to_string(), Value::from(1u64));
        lacked = true;
    }
    if !object.contains_key("latest") {
        let Some(created) = object.get("created").cloned() else {
            return Err("an error with no `created`".to_string());
        };
        object.insert("latest".to_string(), created);
        lacked = true;
    }
    object.insert("logs_index".to_string(), Value::from(logs_index));
    let entry = serde_json::from_value(value).map_err(|error| error.to_string())?;
    Ok(Some((entry, lacked)))
}

/// Rules 3 and 4: `log.next` and `index.next` written from `log`, each
/// synced whole; whether any line was given a count or left out.
async fn rewrite<E: Entry>(log_path: &Path, log_next: &Path, index_next: &Path, collapse: bool) -> Result<bool, Error> {
    let source = File::open(log_path).await.map_err(|source| logs::Error::io(log_path, source))?;
    let mut reader = BufReader::with_capacity(CHUNK, source);
    let created = File::create(log_next).await.map_err(|source| logs::Error::io(log_next, source))?;
    let mut writer = Writer { log: BufWriter::with_capacity(CHUNK, created), path: log_next, index: Vec::new(), offset: 0 };
    let mut line = Vec::new();
    let mut number = 0u64;
    let mut logs_index = 0u64;
    let mut removed = 0u64;
    let mut changed = false;
    // The error line the next may be counted on, written once anything
    // else comes.
    let mut held: Option<E> = None;
    loop {
        line.clear();
        let read = reader.read_until(b'\n', &mut line).await.map_err(|source| logs::Error::io(log_path, source))?;
        // The end, or the torn end of an append.
        if read == 0 || line.last() != Some(&b'\n') {
            break;
        }
        number += 1;
        let error = if contains(&line) {
            error_line::<E>(&line, logs_index + 1).map_err(|why| Error::Line { path: log_path.to_path_buf(), number, why })?
        } else {
            None
        };
        let Some((entry, lacked)) = error else {
            if let Some(kept) = held.take() {
                writer.entry(&kept).await?;
            }
            logs_index += 1;
            if removed == 0 {
                writer.line(&line).await?;
            } else {
                let renumbered = renumber(&line, logs_index).map_err(|why| Error::Line { path: log_path.to_path_buf(), number, why })?;
                writer.line(&renumbered).await?;
            }
            continue;
        };
        changed |= lacked;
        // Rule 3: the same error as the line before, counted on it.
        if let Some(kept) = held.as_mut()
            && kept.error() == entry.error()
            && let Some((count, latest)) = entry.counted()
        {
            kept.count(count, latest);
            removed += 1;
            changed = true;
            continue;
        }
        if let Some(kept) = held.take() {
            writer.entry(&kept).await?;
        }
        logs_index += 1;
        // Rule 4: a tool's error lines are written as they come.
        if collapse {
            held = Some(entry);
        } else {
            writer.entry(&entry).await?;
        }
    }
    if let Some(kept) = held.take() {
        writer.entry(&kept).await?;
    }
    writer.finish(index_next).await?;
    Ok(changed)
}

/// `log.next` as it is written, and the index of what is in it.
struct Writer<'a> {
    log: BufWriter<File>,
    path: &'a Path,
    index: Vec<u8>,
    offset: u64,
}

impl Writer<'_> {
    /// One entry, as `append` writes it.
    async fn entry<E: Entry>(&mut self, entry: &E) -> Result<(), Error> {
        let mut line = serde_json::to_vec(entry).map_err(logs::Error::Json)?;
        line.push(b'\n');
        self.line(&line).await
    }

    /// One newline-ended line, and its index entry.
    async fn line(&mut self, line: &[u8]) -> Result<(), Error> {
        self.log.write_all(line).await.map_err(|source| logs::Error::io(self.path, source))?;
        let length = line.len() as u64;
        self.index.extend_from_slice(&self.offset.to_be_bytes());
        self.index.extend_from_slice(&length.to_be_bytes());
        self.offset += length;
        Ok(())
    }

    /// `log.next` synced whole, and `index.next` written and synced.
    async fn finish(mut self, index_next: &Path) -> Result<(), Error> {
        self.log.flush().await.map_err(|source| logs::Error::io(self.path, source))?;
        self.log.get_ref().sync_all().await.map_err(|source| logs::Error::io(self.path, source))?;
        let mut file = File::create(index_next).await.map_err(|source| logs::Error::io(index_next, source))?;
        file.write_all(&self.index).await.map_err(|source| logs::Error::io(index_next, source))?;
        file.sync_all().await.map_err(|source| logs::Error::io(index_next, source))?;
        Ok(())
    }
}
