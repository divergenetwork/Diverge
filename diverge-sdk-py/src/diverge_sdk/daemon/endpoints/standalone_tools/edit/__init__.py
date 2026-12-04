"""Editing a tool: a patch to its name and its mounts.

One request, one answer. A client names a tool of its own and a patch
(see `daemon.patch`) to the tool's editable members; the daemon applies
it, whole or not at all, and answers that the tool is as the result
states, that no tool is the one named, that the tool is active and its
mounts were left as they are, that the name is another's, forbidden, or
that it failed, and the scope finishes. A connected tool is edited by
`connected_standalone_tools.edit`, and no request here finds one.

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
