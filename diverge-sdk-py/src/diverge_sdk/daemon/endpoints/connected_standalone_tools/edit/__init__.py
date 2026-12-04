"""Editing a connected tool: a patch to its name.

One request, one answer. A client names a connected tool of its own and
a patch (see `daemon.patch`) to the tool's editable members, its name
alone; the daemon applies it, whole or not at all, and answers that the
tool is as the result states, that no connected tool is the one named,
that the name is another's, forbidden, or that it failed, and the scope
finishes. The daemon, the route and the tool it is held from are fixed
at its `create`: a tool reached another way is another create.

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
