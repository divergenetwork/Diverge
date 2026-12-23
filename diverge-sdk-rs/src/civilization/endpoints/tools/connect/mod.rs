//! Serving a tool the civilization runs to a client or another civilization: the
//! scope that civilization's agents reach the tool through, over the civilization
//! connection.
//!
//! A client — an account of this civilization's, or one of its
//! administrators: another civilization, which dialled this one as an
//! account of this one's, or a person — names a tool of this civilization,
//! by its template, and an agent the account holds here with that
//! tool attached; the civilization
//! starts its container if it does not run and answers exactly one
//! response, that it is connected;
//! then the scope stays open, and the client opens channels on it:
//! one per MCP exchange — the five of
//! [`shared::mcp`](crate::shared::mcp), each answered by the tool's
//! server inside the container, the four that answer once with one
//! channel response and the finish, the notifications with one per
//! notification until the tool's run ends — a hold, which keeps the
//! tool running while it is open, and the disconnect, which ends
//! the scope. The finish follows the disconnect, or the client's
//! connection ending: the tool's run ending does not end the scope.
//! Or the civilization answers that no tool is the one named, that the
//! agent named does not have it attached, forbidden, or that it
//! failed, and finishes.
//!
//! # Which tools
//!
//! A tool of this civilization that is nobody's in particular, lazy or
//! eager. The rules:
//!
//! 1. **Nobody's in particular.** The tool of the template named whose
//!    image's `scope` is `template`: one tool, whoever uses it. A tool
//!    that is one agent's own is that agent's and is served to no
//!    connect: naming its template is `NotFound`. An agent's own tools
//!    are reached as the agent, by
//!    [`agents::connect`](crate::civilization::endpoints::agents::connect).
//! 2. **A connect makes no tool.** A tool is there because an agent
//!    declares it or lists it, or an account's agent has it attached:
//!    a template nothing has is `NotFound`, whether or not the
//!    template is on record.
//! 3. **Another civilization's tool is not served on.** One an agent here
//!    lists from another civilization is served by its own civilization, whose
//!    connect this civilization opens: naming one is `NotFound`.
//!
//! # A connect is for an agent
//!
//! Every connect names an agent the account holds on this civilization —
//! the request's `agent`, see
//! [`accounts agents`](crate::civilization::endpoints::accounts::agents) —
//! and a civilization whose agent lists this tool opens a connect of that
//! agent's own. The rules:
//!
//! 1. **Only an account connects.** An account of this civilization's, or
//!    one of its administrators. An agent's container and a tool's
//!    are answered `Forbidden`.
//! 2. **An attached agent.** The agent named is one the account holds
//!    — of its own, never another account's — with this tool
//!    attached. Any other is `NotAttached`, and nothing is connected.
//!    The check is made when the connect opens; a detach, a delete or
//!    the agent's lease running out ends the scope.
//! 3. **One connect, one agent.** Each agent that has the tool is
//!    served over a connect of its own, so the tool is called by each
//!    as a caller of its own, on an MCP session of its own.
//! 4. **The tool is told.** Every call on the scope carries the
//!    account and that `agent` in its
//!    [`Caller`](crate::shared::mcp::attestation::Caller).
//! 5. **The tool may ask that agent something.** Its container puts
//!    an [`agents::message`](crate::civilization::endpoints::agents::message)
//!    to this civilization naming the account and the agent, and this civilization
//!    opens a channel on the connect that is held for them — a
//!    [`Message`](server::channel_request::Message) — which the holder
//!    answers as it would answer that request: see the rules there.
//!    Where two connects are held for one account's agent, the one
//!    opened last is asked.
//!
//! # The scope, the tool's run, and a hold
//!
//! The scope is on the tool, and outlives its runs. The rules:
//!
//! 1. **The scope does not keep a lazy tool running.** A tool whose
//!    image's mode is `lazy` is stopped once nothing holds it and it
//!    has been idle, with the scope still open. Opening the scope
//!    starts the tool, as a use: nothing is held after.
//! 2. **An exchange starts the tool it is put to.** A list, a call or
//!    a read on a scope whose tool is down starts it, and is in
//!    flight into it, which holds it, until it is answered.
//! 3. **A hold keeps it running.** A
//!    [`Hold`](client::channel_request::Frame::Hold) is answered once
//!    the tool runs, and from then to its end the tool is held as it
//!    is by an agent of this civilization's that holds its tools: one that
//!    is being started, has a message on its way, or is active. A
//!    civilization that holds the connect for an agent asks for a hold at
//!    exactly those moments of its agent, and lets it go — the hold's
//!    cancel — when they are over. So a tool is held for another
//!    civilization's agent as it is for one of its own.
//! 4. **The civilization may end a hold.** A tool's run that ends under a
//!    hold ends the hold. Whoever still wants the tool held asks
//!    again at once, which starts it: a held tool that goes down
//!    comes back, as one held by an agent of this civilization's does.
//! 5. **Notifications hold nothing.** A stream of notifications is
//!    the running tool's: it starts no tool, ends with the tool's
//!    run, and does not keep the tool up — as an agent's own stream
//!    from its tools does not. It is opened again once the tool is
//!    up.
//! 6. **An eager tool is held by the scope itself.** A tool whose
//!    image's mode is `eager` is kept running while any agent has it,
//!    and an open scope has it as an agent does: it is kept running
//!    for as long as any scope is open on it. A hold on it is
//!    answered and kept as any is, and changes nothing. A client
//!    holds a tool the same way whichever it is, and is not told
//!    which.
//! 7. **The scope keeps the tool there.** A tool that the last agent
//!    stops declaring and listing while a scope is open on it is not
//!    deleted until the last such scope ends, and is deleted then.
//!
//! What the client sends in
//! a request's `_meta` reaches the tool as sent; what the tool answers
//! is attested by this civilization under `_meta`, as every answer of its
//! own containers is, and the client passes that on.
//!
//! # Who the tool is told is calling
//!
//! Every exchange is stamped with the
//! [`Caller`](crate::shared::mcp::attestation::Caller) as this civilization
//! attests whoever opened the scope: an account as a `client`, an
//! agent's container as the `agent` it is, a tool's container as a
//! `tool`. A client's and a tool's scope is one MCP session in each
//! run of the tool it is served by, closed when the scope ends, or
//! gone with that run. An agent's is the session its
//! own calls into the tool ride, which the scope's end does not
//! close.
//!
//! Split by who SENDS, as everywhere else. A client asks — so the
//! question, the channels it opens and what it answers the civilization's
//! are in [`client`] — and the civilization answers, so the answers and
//! the channels it opens are in [`server`]. Neither side holds both
//! halves of an exchange.

pub mod client;
pub mod server;
