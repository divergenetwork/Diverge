"""Forgetting an agent's record on another civilization.

An agent that lists a tool of another civilization's is held there, by this
civilization's account on it, as one of that account's `accounts agents`
(`civilization.endpoints.accounts.agents`), and this civilization keeps a record of
it beside the agent: see the agent's `external`. One request, one
answer. A client names the agent, by its name or its template and its
index (the latter reaching an agent deleted since whose record is still
kept) and the civilization and route of the record; the civilization deletes its
record, and asks the other civilization once, without waiting, to delete the
agent there. A record of a civilization and route the agent still lists a
tool of is not deleted: the civilization says so with a variant of its own.
Or the civilization answers that no record is the one named, forbidden, or
that it failed, and the scope finishes.

Split by who SENDS, as everywhere else. A client asks, so the question
is in `client`, and the civilization answers, so the answer is in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
