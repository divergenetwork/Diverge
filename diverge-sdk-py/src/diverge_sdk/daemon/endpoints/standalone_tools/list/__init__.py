"""Listing a caller's tools.

A client asks for its tools, narrowed, and the daemon sends every one it
holds under the caller's identity that the request's filter lets through
(by name, by template, by creator, by mode, by activity, by the agents
it is attached to, by tags, all or any, by when it was created), one
response each, oldest created first, then the word that the list is
whole, and keeps the scope open: each tool added, changed or removed, as
the records, the attachments and the runs change, until the client
cancels, the one channel it opens on the scope. A count keeps the list
to the first that many that match. A request that says nothing is every
tool. A caller with no tool that matches is told the list is whole at
once, and watched. A connected tool, another daemon's held here, is
listed by the `connected_standalone_tools` list, and never here.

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
