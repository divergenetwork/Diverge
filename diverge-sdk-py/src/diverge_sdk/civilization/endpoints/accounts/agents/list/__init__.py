"""Listing the agents accounts hold. A client asks for them, narrowed,
and the civilization sends every one its grants reach (the `agents_list`
action of the accounts grant, over the account that holds it) that the
request's filter lets through: by the account that holds it, by the
civilization it is of, by its template, by the tools attached to it, by tags;
one response each, oldest created first, then the word that the list is
whole, and keeps the scope open: each agent added, changed or removed,
as the records change and as leases run out, until the client cancels,
the one channel it opens on the scope. Each is the account, the agent's
four members, the tools attached, when its lease ends, its tags, when it
was created and by whom. A count keeps the list to the first that many
that match. A request that says nothing is every agent the grants reach.
A caller whose grants reach none that matches is told the list is whole
at once, and watched.

Split by who SENDS, as everywhere else. A client asks, so the question
is in `client`, and the civilization answers, so the answer is in `server`.
Neither side holds both halves of the exchange."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
