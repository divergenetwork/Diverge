//! One request, carried to its tool's program and its response
//! carried back.

use std::convert::Infallible;
use std::io;
use std::pin::pin;
use std::sync::Arc;

use axum::body::{Body, BodyDataStream};
use axum::http::{HeaderName, HeaderValue, StatusCode};
use axum::response::Response;
use bytes::Bytes;
use diverge_sdk::CHUNK_SIZE;
use diverge_sdk::shared::containers::frontend::output::{self, Owned};
use diverge_sdk::shared::containers::frontend::request::Head;
use futures_util::StreamExt as _;
use hyper::upgrade::{OnUpgrade, Upgraded};
use hyper_util::rt::TokioIo;
use tokio::io::{AsyncReadExt as _, AsyncWriteExt as _, ReadHalf, WriteHalf};
use tokio::sync::{mpsc, oneshot};

use super::serve::status;
use crate::civilization::Civilization;
use crate::containers::{Door, DoorFrames, ToolKey};
use crate::serve::files;

/// The caller's side of one request, past its head: the body it
/// sends, the connection it would switch protocols on, and where its
/// response is handed back.
pub(super) struct Caller {
    /// The request's body, piece by piece.
    pub body: BodyDataStream,
    /// The connection after a switch of protocols, for a request that
    /// asked for one.
    pub upgrade: Option<OnUpgrade>,
    /// Where the response goes. Dropped unsent, the caller is answered
    /// `502`.
    pub respond: oneshot::Sender<Response>,
}

/// The caller's connection after a switch, its read half and its
/// write half.
type Reading = ReadHalf<TokioIo<Upgraded>>;
type Writing = WriteHalf<TokioIo<Upgraded>>;

/// How large a piece is read off a switched connection at a time: at
/// most one frame, [`CHUNK_SIZE`].
const READ: usize = CHUNK_SIZE;

/// Carry one request through `door` to the program of `tool`, and its
/// response back, until the response is whole, the caller is gone, or the
/// civilization stops.
///
/// The rules:
///
/// 1. **The tool is up first.** It is started if it is
///    down, as a frontend request or an API request of a client's starts
///    it. One that could not be is `502`, with an empty body.
/// 2. **The civilization's stop ends it** where it stands: the caller is
///    answered `502`, with an empty body, where no head was sent, and its
///    connection is closed, a switched one included, where one was.
/// 3. **The tool is held for the whole of it**: the
///    [`Opened`](crate::containers::Opened) is a
///    use of the container, which keeps it up, and is let go at the
///    end.
/// 4. **A body cut short is not taken for a whole one.** A request that
///    ends before its response was whole is dropped at the tool, by its
///    answer let go of, before its body is: the body is taken back if
///    nothing asked for it, and only then ends.
pub(super) async fn forward(civilization: Arc<Civilization>, tool: ToolKey, door: Door, head: Head, caller: Caller) {
    let mut stop = civilization.stop.subscribe();
    // Rule 1. The response is dropped unsent, which is the `502`.
    let Ok(opened) = files::open_tool(&civilization, tool, door.cause()).await else {
        return;
    };
    opened.touch();
    let (pieces, taken) = mpsc::channel::<Bytes>(1);
    let stream = futures_util::stream::unfold(taken, |mut taken| async move { taken.recv().await.map(|piece| (Ok::<Bytes, Infallible>(piece), taken)) });
    let Ok((mut frames, write_id)) = opened.door(door, head, stream).await else {
        return;
    };
    let mut pieces = Some(pieces);
    tokio::select! {
        () = relay(&mut pieces, &mut frames, caller) => {}
        // Rule 2.
        _ = stop.wait_for(|stop| *stop) => {}
    }
    // Rule 4.
    drop(frames);
    opened.forget(write_id).await;
    drop(pieces);
}

/// Feed the caller's body to the tool and relay the tool's answer
/// to the caller, each as a future of its own so that neither waits on
/// the other, until the answer is over or the caller is gone.
async fn relay(pieces: &mut Option<mpsc::Sender<Bytes>>, frames: &mut DoorFrames, caller: Caller) {
    let Caller { body, upgrade, respond } = caller;
    let (switch, switched) = oneshot::channel();
    let mut feeding = pin!(feeding(pieces, body, upgrade.is_some().then_some(switched)));
    let mut answering = pin!(answering(frames, respond, upgrade, switch));
    let mut fed = false;
    loop {
        tokio::select! {
            () = &mut answering => return,
            gone = &mut feeding, if !fed => {
                if gone {
                    return;
                }
                fed = true;
            }
        }
    }
}

/// The caller's body, to the tool. `true` when the caller is gone:
/// its body broke, or its switched connection did.
///
/// In order:
///
/// 1. Every piece of the request's body, in pieces of at
///    most [`CHUNK_SIZE`].
/// 2. For a request that asked to switch protocols, the answer's head
///    is waited for: on a switch, every piece the caller then sends on
///    the connection, until it closes its side.
/// 3. The body's end, which is `pieces` let go of. Where the caller is gone
///    it is not, so that a body cut short does not end.
///
/// A tool that takes no more ends the feeding where it stands: the
/// answer's own end is what follows.
async fn feeding(pieces: &mut Option<mpsc::Sender<Bytes>>, mut body: BodyDataStream, switched: Option<oneshot::Receiver<Option<Reading>>>) -> bool {
    let Some(sender) = pieces.as_ref() else {
        return false;
    };
    // Step 1.
    while let Some(piece) = body.next().await {
        let Ok(mut piece) = piece else {
            return true;
        };
        while !piece.is_empty() {
            let chunk = piece.split_to(piece.len().min(CHUNK_SIZE));
            if sender.send(chunk).await.is_err() {
                return false;
            }
        }
    }
    // Step 2.
    if let Some(switched) = switched
        && let Ok(Some(mut reading)) = switched.await
    {
        let mut buffer = vec![0u8; READ];
        loop {
            match reading.read(&mut buffer).await {
                Ok(0) => break,
                Ok(read) => {
                    if sender.send(Bytes::copy_from_slice(&buffer[..read])).await.is_err() {
                        return false;
                    }
                }
                Err(_) => return true,
            }
        }
    }
    // Step 3.
    *pieces = None;
    false
}

/// The tool's answer, to the caller, until it is over: read to its finish,
/// or stopped before that — the caller
/// gone, or the answer not one a response is made of.
///
/// The rules:
///
/// 1. The first frame is the `Head`: the response's status and
///    headers. A `101` to a request that asked to switch protocols
///    switches the connection, and every `Body` after it is written to
///    the caller as it is; any other head begins a response whose body
///    every `Body` after it is a piece of.
/// 2. The finish after a head is the response whole: its body ended,
///    or the switched connection's write side closed.
/// 3. An answer with no head — a finish first, an `Error` first, a
///    `Body` first, a stream that breaks first, a head whose
///    status is none — is no response: `502`, with an empty body. An
///    `Error`'s content goes nowhere.
/// 4. An `Error`, a second `Head`, or a
///    stream that breaks, after the head, is the response broken off:
///    the caller's connection is closed, and no status follows.
/// 5. The caller gone — its response no longer wanted — ends it.
async fn answering(frames: &mut DoorFrames, respond: oneshot::Sender<Response>, mut upgrade: Option<OnUpgrade>, switch: oneshot::Sender<Option<Reading>>) {
    let mut respond = Some(respond);
    let mut switch = Some(switch);
    let mut out = Out::Unanswered;
    loop {
        let item = match (&mut out, &mut respond) {
            (Out::Body(pieces), _) => tokio::select! {
                item = frames.next() => item,
                // Rule 5.
                () = pieces.closed() => return,
            },
            (Out::Unanswered, Some(respond)) => tokio::select! {
                item = frames.next() => item,
                // Rule 5.
                () = respond.closed() => return,
            },
            _ => frames.next().await,
        };
        match item {
            // Rule 1.
            Some(Ok(Owned::Head(head))) => {
                let Some(respond) = respond.take() else {
                    // Rule 4.
                    out.broken().await;
                    return;
                };
                let switching = if head.status == StatusCode::SWITCHING_PROTOCOLS.as_u16() { upgrade.take() } else { None };
                match switching {
                    Some(upgrade) => {
                        let Some(response) = response(&head, Body::empty()) else {
                            let _ = respond.send(status(StatusCode::BAD_GATEWAY));
                            return;
                        };
                        if respond.send(response).is_err() {
                            return;
                        }
                        let Ok(upgraded) = upgrade.await else {
                            return;
                        };
                        let (reading, writing) = tokio::io::split(TokioIo::new(upgraded));
                        if let Some(switch) = switch.take() {
                            let _ = switch.send(Some(reading));
                        }
                        out = Out::Switched(writing);
                    }
                    None => {
                        let (pieces, taken) = mpsc::channel(1);
                        let Some(response) = response(&head, Body::from_stream(body(taken))) else {
                            let _ = respond.send(status(StatusCode::BAD_GATEWAY));
                            return;
                        };
                        if respond.send(response).is_err() {
                            return;
                        }
                        if let Some(switch) = switch.take() {
                            let _ = switch.send(None);
                        }
                        out = Out::Body(pieces);
                    }
                }
            }
            Some(Ok(Owned::Body(bytes))) => match &mut out {
                // Rule 3.
                Out::Unanswered => {
                    if let Some(respond) = respond.take() {
                        let _ = respond.send(status(StatusCode::BAD_GATEWAY));
                    }
                    return;
                }
                Out::Body(pieces) => {
                    if pieces.send(Piece::Body(bytes)).await.is_err() {
                        return;
                    }
                }
                Out::Switched(writing) => {
                    if writing.write_all(&bytes).await.is_err() {
                        return;
                    }
                }
            },
            // Rules 3 and 4.
            Some(Ok(Owned::Error(_))) | Some(Err(_)) => {
                if let Some(respond) = respond.take() {
                    let _ = respond.send(status(StatusCode::BAD_GATEWAY));
                }
                out.broken().await;
                return;
            }
            None => {
                match out {
                    // Rule 3.
                    Out::Unanswered => {
                        if let Some(respond) = respond.take() {
                            let _ = respond.send(status(StatusCode::BAD_GATEWAY));
                        }
                    }
                    // Rule 2.
                    Out::Body(pieces) => {
                        let _ = pieces.send(Piece::Whole).await;
                    }
                    Out::Switched(mut writing) => {
                        let _ = writing.shutdown().await;
                    }
                }
                return;
            }
        }
    }
}

/// Where the answer's frames after the head go.
enum Out {
    /// No head yet.
    Unanswered,
    /// A response's body.
    Body(mpsc::Sender<Piece>),
    /// A switched connection's write half.
    Switched(Writing),
}

impl Out {
    /// The response broken off after its head: a body ended with an
    /// error, which closes the caller's connection, and a switched
    /// connection closed by its drop.
    async fn broken(&mut self) {
        if let Out::Body(pieces) = self {
            let _ = pieces.send(Piece::Broken).await;
        }
    }
}

/// One thing a response's body is told.
enum Piece {
    /// A piece of it.
    Body(Bytes),
    /// It is whole.
    Whole,
    /// It broke off.
    Broken,
}

/// A response's body, from the pieces it is told. The rules:
///
/// 1. Every `Body` is a piece of it, as it came.
/// 2. `Whole` ends it.
/// 3. `Broken`, and the sender gone with neither said — the request
///    dropped at the civilization's stop — end it with an error, which
///    closes the caller's connection: a body cut short is never one a
///    caller takes for whole.
fn body(taken: mpsc::Receiver<Piece>) -> impl futures_util::Stream<Item = Result<Bytes, io::Error>> {
    futures_util::stream::unfold(Some(taken), |taken| async move {
        let mut taken = taken?;
        match taken.recv().await {
            // Rule 1.
            Some(Piece::Body(bytes)) => Some((Ok(bytes), Some(taken))),
            // Rule 2.
            Some(Piece::Whole) => None,
            // Rule 3.
            Some(Piece::Broken) | None => Some((Err(io::Error::other("the response was broken off")), None)),
        }
    })
}

/// The response `head` states, with `body`: `None` for a status that
/// is none. A header that is not one is left out.
fn response(head: &output::Head, body: Body) -> Option<Response> {
    let mut response = Response::new(body);
    *response.status_mut() = StatusCode::from_u16(head.status).ok()?;
    for (name, value) in &head.headers {
        if let (Ok(name), Ok(value)) = (HeaderName::from_bytes(name.as_bytes()), HeaderValue::from_str(value)) {
            response.headers_mut().append(name, value);
        }
    }
    Some(response)
}
