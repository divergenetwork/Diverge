//! Whom a request is asked for: the member every request of the
//! daemon's wire may carry beside `relay`.

use serde::{Deserialize, Serialize};

use crate::shared::Identity;

/// The clients a request is asked for, furthest first: every request of
/// the daemon's wire carries this as an optional member, `via`, an array
/// of identities; absent, or empty, the account the connection is asks
/// for itself. The rules:
///
/// 1. **A relay adds the client it relays for.** A daemon that hands a
///    request on — see [`Relay`](crate::shared::relay::Relay) — puts
///    the identity of the account it read the request from at the end
///    of the request's `via`: the identity its handshake established,
///    the daemon's own word. The daemon that serves the request adds
///    nothing. So a request relayed from A through B to C is read at
///    C as B's, with `via` `[A]`; one relayed on from C to D is read
///    there as C's, with `via` `[A, B]`.
/// 2. **The account's own word before that.** What a request arrives
///    with is the word of the account that sent it, which may state it
///    itself; the account it is read from is the one that vouches for
///    it, and everything it states stands behind that account alone.
///    So a client can name only what is behind itself, and nothing
///    behind another account.
/// 3. **It changes no judgment.** Every grant is judged on the account
///    the request is read from; `via` allows nothing and forbids
///    nothing.
/// 4. **It is part of who asks.** The daemon names a client as its
///    account and its `via` wherever it says who asked — the sender of
///    a log entry, the creator of a record, the caller a tool is told
///    of — and a tool that messages an account's agent names that
///    agent by both: see
///    [`agents::message`](crate::daemon::endpoints::agents::message).
/// 5. **A container's request adds nothing.** A container of the
///    daemon's that relays a request has no identity of its own to add:
///    it asks as the daemon it runs on, which is the account the next
///    daemon reads.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(transparent)]
pub struct Via(pub Vec<Identity>);
