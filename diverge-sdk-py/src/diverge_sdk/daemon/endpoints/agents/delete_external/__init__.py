"""Forgetting an agent's record on another daemon.

An agent that lists a tool of another daemon's is held there, by this
daemon's account on it, as one of that account's `accounts agents`
(`daemon.endpoints.accounts.agents`), and this daemon keeps a record of
it beside the agent: see the agent's `external`. One request, one
answer. A client names the agent, by its name or its template and its
index (the latter reaching an agent deleted since whose record is still
kept) and the daemon and route of the record; the daemon deletes its
record, and asks the other daemon once, without waiting, to delete the
agent there. A record of a daemon and route the agent still lists a
tool of is not deleted: the daemon says so with a variant of its own.
Or the daemon answers that no record is the one named, forbidden, or
that it failed, and the scope finishes.

Split by who SENDS, as everywhere else. A client asks, so the question
is in `client`, and the daemon answers, so the answer is in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
