"""Serving a tool the daemon runs to another daemon: the scope that
daemon's agents reach the tool through, over the daemon connection.

A client (another daemon, come through a provider as a client of this
one, or any other requester the grants reach: an account, an agent's
container or a tool's) names a tool of the caller's on record; the
daemon starts its container if it does not run, holds it while the scope
is open, and answers exactly one response, that it is connected, with
the image and the template the tool was made from; then the scope stays
open, and the client opens channels on it: one per MCP exchange (the
five of `shared.mcp`, each answered by the tool's server inside the
container) and the disconnect, which ends the scope. The finish follows
the disconnect, the tool's run ending, however it ends, or the client's
connection ending. Or the daemon answers that no tool of the caller's is
the one named, forbidden, or that it failed, and finishes. A connected
tool (another daemon's) is no tool of this family, and is not served on.

The scope holds the tool: while it is open the tool is held by it, with
or without an exchange in flight, as it is by an active agent it is
attached to. What the client sends in a request's `_meta` reaches the
tool as sent; what the tool answers is attested by this daemon under
`_meta`, and the client passes that on.

Who the tool is told is calling: every exchange is stamped with the
`shared.mcp.attestation.Caller` as this daemon attests whoever opened
the scope: an account as a `client`, an agent's container as the
`agent` it is, a tool's container as a `tool`. A client's and a tool's
scope is one MCP session in the tool, closed when the scope ends; an
agent's is the session its own calls into the tool ride, which the
scope's end does not close.

Split by who SENDS: the question and the channels are in `client`, the
answers in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
