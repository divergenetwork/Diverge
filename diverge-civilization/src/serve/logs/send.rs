//! Reading a book, and watching it: the loop the endpoint runs once it
//! knows whose log it is.

use chrono::{DateTime, Utc};
use diverge_sdk::wire::encode::Encode;
use diverge_sdk::wire::frame::client::ClientFrame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;
use tokio::sync::watch;

use crate::civilization::Civilization;
use crate::logs::{self, Book, Entry};
use crate::serve::reply;

/// What a logs request says of the span: everything but the type,
/// which is the endpoint's `keep`.
pub struct Span {
    /// The first `logs_index` to read.
    pub from: Option<u64>,
    /// The last `logs_index` to read.
    pub to: Option<u64>,
    /// The earliest `created` to read: where a walk back for `last`
    /// stops. Whether an item is sent is `keep`'s to say.
    pub created_from: Option<DateTime<Utc>>,
    /// The latest `created` to read.
    pub created_to: Option<DateTime<Utc>>,
    /// Begin at the last this-many items `keep` lets through.
    pub last: Option<u64>,
    /// How many items to send at most.
    pub count: Option<u64>,
    /// Whether to watch.
    pub watch: Option<bool>,
}

/// Rules 1 to 3 and 5 to 7: send every item of `book`'s log the span
/// holds and `keep` lets through, each as `frame` makes it, beginning
/// at the last of them where the span says so, watching `latest` if
/// asked, with `watched` sent once the history is, and the latest
/// error sent again each time it is counted; `rewrites` is the log's,
/// shared by every read; `is_cancel` reads a channel request's
/// payload. The handler finishes the scope after.
pub async fn send<B: Book, F: Encode>(
    scope: &ScopeHandle,
    civilization: &Civilization,
    book: B,
    rewrites: &logs::Rewrites,
    mut latest: watch::Receiver<u64>,
    span: &Span,
    keep: impl Fn(&B::Entry) -> bool,
    frame: impl Fn(B::Entry) -> F,
    watched: F,
    is_cancel: fn(&[u8]) -> bool,
) -> Result<(), logs::Error> {
    let watching = span.watch.unwrap_or(false);
    let cap = span.count.unwrap_or(u64::MAX);
    let mut sent = 0u64;
    let mut next = span.from.unwrap_or(1).max(1);
    // Rule 7.
    let mut again = logs::Again::new();
    // Rule 6: where the last of them begin, found against the client's
    // cancel, since a filter that lets little through walks far.
    if let Some(last) = span.last {
        let count = logs::count(&civilization.logs, book).await?;
        let to = span.to.unwrap_or(u64::MAX).min(count);
        tokio::select! {
            start = logs::last(&civilization.logs, book, rewrites, next, to, last, span.created_from, &keep) => next = next.max(start?),
            _ = cancel(scope, is_cancel) => return Ok(()),
        }
    }
    let mut live = false;
    loop {
        if read_through(scope, civilization, book, rewrites, span, &keep, &frame, &mut again, &mut next, &mut sent, cap).await? {
            return Ok(());
        }
        if !watching {
            return Ok(());
        }
        // Rule 5.
        if !live {
            reply::reply(scope, &watched).await;
            live = true;
        }
        let deadline = span.created_to.and_then(|to| (to - Utc::now()).to_std().ok());
        tokio::select! {
            changed = latest.changed() => {
                if changed.is_err() {
                    return Ok(());
                }
            }
            cancelled = cancel(scope, is_cancel) => {
                if cancelled {
                    return Ok(());
                }
            }
            () = wait(deadline) => {
                return Ok(());
            }
        }
    }
}

/// Send the error kept in `again` once more where it was counted since,
/// then every item from `next` through the log's end that the filter
/// yields, moving `next` past what was looked at; `true` when nothing
/// more can come — the count met, `logs_index_to` reached, or an item
/// later than `created_to` seen. An item sent again counts toward no
/// `count`.
async fn read_through<B: Book, F: Encode>(
    scope: &ScopeHandle,
    civilization: &Civilization,
    book: B,
    rewrites: &logs::Rewrites,
    span: &Span,
    keep: &impl Fn(&B::Entry) -> bool,
    frame: &impl Fn(B::Entry) -> F,
    again: &mut logs::Again<B::Entry>,
    next: &mut u64,
    sent: &mut u64,
    cap: u64,
) -> Result<bool, logs::Error> {
    let to = span.to.unwrap_or(u64::MAX);
    let watched = logs::watched(&civilization.logs, book, rewrites, again.index(), *next, to).await?;
    let count = watched.length;
    // Rule 7.
    if let Some(counted) = again.read(watched.again, count) {
        reply::reply(scope, &frame(counted)).await;
    }
    for item in watched.items {
        if span.created_to.is_some_and(|bound| item.created() > bound) {
            return Ok(true);
        }
        if keep(&item) {
            again.sent(&item, count);
            reply::reply(scope, &frame(item)).await;
            *sent += 1;
            if *sent >= cap {
                return Ok(true);
            }
        }
    }
    *next = (*next).max(to.min(count) + 1);
    Ok(span.to.is_some_and(|bound| count >= bound))
}

/// Whether the watch is over for the client: it cancelled — the one
/// channel it may open, read and never answered — or its inbox closed,
/// the client's connection gone and nobody left to send to, as
/// [`cancelled`](crate::serve::files::cancelled) ends a watch. A watch
/// waiting past a closed inbox would outlive its client until the
/// record is deleted, and hold its connection's end with it. The
/// finish is the handler's either way.
pub async fn cancel(scope: &ScopeHandle, is_cancel: fn(&[u8]) -> bool) -> bool {
    loop {
        let Some(bytes) = scope.recv_channel_request().await else {
            return true;
        };
        if let Ok(ClientFrame::ChannelRequest { payload, .. }) = ClientFrame::decode(&bytes)
            && is_cancel(payload)
        {
            return true;
        }
    }
}

/// The clock passing `created_to`, when there is one; never,
/// otherwise.
async fn wait(deadline: Option<std::time::Duration>) {
    match deadline {
        Some(deadline) => tokio::time::sleep(deadline).await,
        None => std::future::pending().await,
    }
}
