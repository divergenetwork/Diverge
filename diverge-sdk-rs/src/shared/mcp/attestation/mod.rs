//! What the civilization attests under `_meta`, as types: written by the
//! civilization, read by the container on the other side.
//!
//! One object under [`KEY`](super::KEY), tagged `kind`: the
//! [`Caller`] on a request, the [`Tool`] on an answer — one or the
//! other, which side the `_meta` is on saying which, so there is no
//! union to read and no ambiguity.
//!
//! The caller is who the civilization established, never who the request
//! says: from inside the harness, the [`Agent`] whose container sent
//! the call, with its image and its key (`agent`); from outside, a
//! client reaching the tool over a connect, by the identity the
//! civilization established at its handshake and the agent the connect
//! is for, one the account holds there with the tool attached
//! (`client`) —
//! stamped by the serving civilization on every exchange before it reaches
//! the tool, in place of whatever the connector stamped. The tool is
//! this civilization's own word on everything the tool answers: its `kind`
//! `tool`, with the image its container was made from, the template it
//! was made from and whose it is; a tool this civilization runs and a tool
//! another civilization runs one shape, told
//! apart by the owner; what this civilization cannot see of another civilization's
//! tool — its image, its template — the civilization that runs it told
//! once, in the answer that opened the connect, and this civilization
//! attests it as its own stamp, replacing whatever that civilization
//! stamped. A stamp from outside is never trusted, either way.
//!
//! The two sides read differently. A tool container receives every
//! request and every notification of a caller's session carrying
//! that caller: [`request`] reads a
//! request's `_meta` as the [`Caller`], and is for tools in tool
//! containers alone. An agent container receives the answers — the
//! result of a call and of a read, each entry of a list, each
//! notification — each carrying
//! the answering tool: [`response`] reads an answer's `_meta` as the
//! [`Tool`], and is for agents in agent containers alone. Either read
//! refuses a `_meta` the civilization did not attest that way, with the
//! [`Error`].
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod account_agent;
mod agent;
mod attested;
mod caller;
mod error;
mod request;
mod response;
mod tool;

pub use account_agent::*;
pub use agent::*;
pub use attested::*;
pub use caller::*;
pub use error::*;
pub use request::*;
pub use response::*;
pub use tool::*;
