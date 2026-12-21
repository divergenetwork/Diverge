//! Who is calling, on a request.

use serde::{Deserialize, Serialize};

use super::{Agent, ConnectedAgent, Tool};
use crate::shared::Identity;

/// The caller, as the daemon attests it on the `_meta` of the four
/// requests a tool receives — `list_tools`, `list_resources`,
/// `call_tool`, `read_resource` — and on the `diverge.network` header
/// of every frontend request and every API request (see
/// [`header`](crate::shared::mcp::header)). Tagged `kind`, four kinds,
/// one for each kind of requester a daemon has. The rules:
///
/// 1. **An agent.** An [`Agent`] of the daemon that runs the tool:
///    `kind` `agent`, with its image and its key. It is the same
///    caller whichever way the agent comes — an MCP call its
///    container sent, or a connect, a frontend request or an API
///    request it put to the daemon over its own daemon connection —
///    so a tool knows one agent by one caller. It carries no scope.
/// 2. **A client.** An account of that daemon's reaching the tool over
///    a connect, a frontend request or an API request: `kind`
///    `client`, the identity the daemon established at the handshake
///    and the scope's id — and, over a connect that stated one, the
///    agent of the account's the connect is held for, as the account
///    named it: see [`ConnectedAgent`]. Nothing more: not that
///    agent's image, and not its name.
/// 3. **A tool.** A tool container of that daemon's reaching the tool
///    over its own daemon connection, by a connect, a frontend request
///    or an API request: `kind` `tool`, the tool as the daemon attests
///    one, and the scope's id.
/// 3a. **The public.** Whoever sent an HTTP request to a public URL
///    the tool is [exposed](crate::daemon::expose) at: `kind`
///    `public`, and the id of the one request, as a scope's is.
///    Nothing else is known of it, and the daemon judged no grant for
///    it: what the public may do is the tool's program's to decide.
///    It comes by a frontend request or an API request only, never by
///    an MCP call.
/// 4. **Nothing a caller says of itself is trusted.** Every member is
///    the daemon's own word, set in place of whatever the caller sent
///    — but for a client's `agent`, which is the account's word and
///    is there as such: the daemon vouches that the account said it
///    when it opened the connect, and for nothing it says.
/// 5. **A scope is one scope's.** A client's and a tool's `scope` is
///    minted for the one connect, frontend or API scope the call came
///    on, so two scopes of one caller are two callers to a tool, and
///    two MCP sessions. An agent has none, and one session with each
///    tool, whichever way it comes.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Caller {
    /// An agent of this daemon's, calling from its container:
    /// `{"kind":"agent","image":{…},"template":…,"index":…,"name":…}`.
    Agent(Agent),
    /// A client of this daemon's, calling over a connect, a frontend
    /// request or an API request:
    /// `{"kind":"client","identity":{"issuer":…,"subject":…},"scope":…}`,
    /// with `"agent":{"template":…,"index":…}` beside them over a
    /// connect that stated one.
    Client {
        /// The account the connection is: the identity its token
        /// established — as every `Creator::Client` names the same
        /// client.
        identity: Identity,
        /// Whom the account asks for, where the connect, frontend or
        /// API request came with a `via` — a connect relayed to this
        /// daemon through others: see [`Via`](crate::shared::via::Via).
        /// Absent, itself. With `identity` and `agent` it is what a
        /// tool names the agent by to message it.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        via: Option<crate::shared::via::Via>,
        /// The scope the call came on: a random version 4 UUID,
        /// lowercase and hyphenated, which the daemon minted for that
        /// one connect, frontend or API scope. Every call on one scope
        /// carries the same; nothing is kept to make two scopes'
        /// differ but the randomness.
        scope: String,
        /// The agent of the account's the connect is held for, where
        /// the connect's request stated one: the account's word —
        /// rule 4 — and the same on every call of the scope. Absent
        /// over a connect that stated none, on a frontend request
        /// and on an API request. With `identity` it is what a tool
        /// names that agent by to message it: see
        /// [`agents::message`](crate::daemon::endpoints::agents::message).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        agent: Option<ConnectedAgent>,
    },
    /// A tool container of this daemon's, calling over its own daemon
    /// connection by a connect, a frontend request or an API request:
    /// `{"kind":"tool","tool":{"kind":"tool",…},"scope":…}`.
    Tool {
        /// The tool calling, as the daemon attests a tool: its image,
        /// its template and whose it is. A tool another daemon runs
        /// never calls here, so its owner is never that. See [`Tool`].
        tool: Tool,
        /// The scope the call came on, as a client's is: a random
        /// version 4 UUID the daemon minted for that one connect,
        /// frontend or API scope.
        scope: String,
    },
    /// The public, calling by an HTTP request to a URL the tool is
    /// exposed at: `{"kind":"public","scope":…}`.
    Public {
        /// The request it came on, as a scope: a random version 4
        /// UUID, lowercase and hyphenated, which the daemon minted for
        /// that one request. Two requests of one member of the public
        /// are two callers: nothing tells them one.
        scope: String,
    },
}
