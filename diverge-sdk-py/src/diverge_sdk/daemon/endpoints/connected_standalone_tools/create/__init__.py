"""Holding another daemon's tool under a name.

One request, one answer. A client names the daemon a tool is on, by a
record of `daemons`, a route beyond it, the tool as that daemon names it,
and the name it wants the tool held under here; the daemon records the
tool and answers that it is created, that the name is already in use,
forbidden, or that it failed, and the scope finishes. Nothing is
connected now: while an agent the tool is attached to uses it, the daemon
opens that daemon's `standalone_tools.connect` naming the tool, and lets
it go when nothing has used the tool for `idle_seconds`.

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
