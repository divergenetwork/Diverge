"""Deleting an agent an account holds.

One request, one answer. A client names the agent, and the account where
it is not the client's own; the civilization deletes the record, with every
tool attached to it, and ends every connect held for it. An agent a
connect holds a tool for is not deleted: the civilization says so with a
variant of its own. Or the civilization answers that the account holds no such
agent, forbidden, or that it failed, and the scope finishes.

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
