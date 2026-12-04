"""Asking how much of its own disk a standalone tool's container is
using.

One request, one answer. A client names a standalone tool; the daemon
asks the provider of the container it is deployed in and answers with
the count in bytes, or with why there is none, and the scope finishes.
Nothing is started for it: a standalone tool with no container running
is answered `NotDeployed`. See `usage` for the rules, which are the same
for every request that asks one.

Split by who SENDS, as everywhere else. A client asks — so the question
is in `client` — and the daemon answers, so the answer is in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
