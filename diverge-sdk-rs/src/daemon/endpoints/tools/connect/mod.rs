//! Serving a tool the daemon runs to a client or another daemon: the
//! scope that daemon's agents reach the tool through, over the daemon
//! connection.
//!
//! A client — another daemon, which dialled this one as an account of
//! this one's, or any other requester the grants reach: an account, an
//! agent's container or a tool's — names a tool of this daemon, by its
//! template; the daemon
//! starts its container if it does not run, holds it while the scope
//! is open, and answers exactly one response, that it is connected;
//! then the scope stays open, and the client opens channels on it:
//! one per MCP exchange — the five of
//! [`shared::mcp`](crate::shared::mcp), each answered by the tool's
//! server inside the container, the four that answer once with one
//! channel response and the finish, the notifications with one per
//! notification until the scope ends — and the disconnect, which ends
//! the scope. The finish follows the disconnect, the tool's run
//! ending, however it ends, or the client's connection ending. Or the
//! daemon answers that no tool is the one named,
//! forbidden, or that it failed, and finishes.
//!
//! # Which tools
//!
//! A tool of this daemon that is nobody's in particular, lazy or
//! eager. The rules:
//!
//! 1. **Nobody's in particular.** The tool of the template named whose
//!    image's `scope` is `template`: one tool, whoever uses it. A tool
//!    that is one agent's own is that agent's and is served to no
//!    connect: naming its template is `NotFound`. An agent's own tools
//!    are reached as the agent, by
//!    [`agents::connect`](crate::daemon::endpoints::agents::connect).
//! 2. **A connect makes no tool.** A tool is there because an agent
//!    declares it or lists it: a template no agent has is `NotFound`,
//!    whether or not the template is on record.
//! 3. **Another daemon's tool is not served on.** One an agent here
//!    lists from another daemon is served by its own daemon, whose
//!    connect this daemon opens: naming one is `NotFound`.
//!
//! # A connect held for an agent
//!
//! A daemon whose agent lists this tool opens a connect of that
//! agent's own and says so: the request's `agent`, the agent's
//! template and index on its own daemon. The rules:
//!
//! 1. **One connect, one agent.** Each agent that has the tool is
//!    served over a connect of its own, so the tool is called by each
//!    as a caller of its own, on an MCP session of its own.
//! 2. **The tool is told.** Every call on the scope carries the
//!    account and that `agent` in its
//!    [`Caller`](crate::shared::mcp::attestation::Caller), the agent
//!    as the account's word.
//! 3. **The tool may ask that agent something.** Its container puts
//!    an [`agents::message`](crate::daemon::endpoints::agents::message)
//!    to this daemon naming the account and the agent, and this daemon
//!    opens a channel on the connect that is held for them — a
//!    [`Message`](server::channel_request::Message) — which the holder
//!    answers as it would answer that request: see the rules there.
//!    Where two connects are held for one account's agent, the one
//!    opened last is asked.
//! 4. **A connect that states no agent is asked nothing.** One made
//!    by hand is a client using the tool, and no message reaches it.
//! 5. **Only an account states one.** An agent's container and a
//!    tool's are callers this daemon attests itself, and a connect of
//!    theirs that states an agent is the connect's error.
//!
//! # The scope holds the tool
//!
//! While the scope is open the tool is held by it, with or without an
//! exchange in flight, as it is by an
//! active agent that has it: it does not stop while the scope is
//! open unless its container ends, and a scope opened
//! on a tool already running is a use of it. An eager tool is held by
//! a scope exactly as a lazy one is. The rules:
//!
//! 1. **The scope keeps the tool there.** A tool that the last agent
//!    stops declaring and listing while a scope is open on it is not
//!    deleted until the last such scope ends, and is deleted then.
//! 2. **Its owner's delete ends the scope.** A tool an agent owns goes
//!    with that agent's delete, whatever is connected to it: the scope
//!    finishes.
//!
//! What the client sends in
//! a request's `_meta` reaches the tool as sent; what the tool answers
//! is attested by this daemon under `_meta`, as every answer of its
//! own containers is, and the client passes that on.
//!
//! # Who the tool is told is calling
//!
//! Every exchange is stamped with the
//! [`Caller`](crate::shared::mcp::attestation::Caller) as this daemon
//! attests whoever opened the scope: an account as a `client`, an
//! agent's container as the `agent` it is, a tool's container as a
//! `tool`. A client's and a tool's scope is one MCP session in the
//! tool, closed when the scope ends. An agent's is the session its
//! own calls into the tool ride, which the scope's end does not
//! close.
//!
//! Split by who SENDS, as everywhere else. A client asks — so the
//! question, the channels it opens and what it answers the daemon's
//! are in [`client`] — and the daemon answers, so the answers and
//! the channels it opens are in [`server`]. Neither side holds both
//! halves of an exchange.

pub mod client;
pub mod server;
