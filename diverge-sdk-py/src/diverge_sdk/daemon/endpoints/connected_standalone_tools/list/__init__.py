"""Listing a caller's connected tools.

A client asks for its connected tools, narrowed, and the daemon sends
every one it holds under the caller's identity that the request's filter
lets through (by name, by daemon, by creator, by activity, by whether
its connect is held, by the agents and templates it is attached to, by
tags, all or any, by when it was created), one response each, oldest
created first, then the word that the list is whole, and keeps the scope
open: each tool added, changed or removed, until the client cancels, the
one channel it opens on the scope. A count keeps the list to the first
that many that match. A request that says nothing is every connected
tool. A caller with none that matches is told the list is whole at once,
and watched.

Split by who SENDS, as everywhere else: the question is in `client`,
the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
