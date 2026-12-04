"""Getting one connected tool.

One request, one answer. A client names a connected tool of its own; the
daemon answers with the tool as a list would report it, that no
connected tool of the caller's is the one named, or that it failed, and
the scope finishes. The tool is named by its name, or by the daemon it
is on, the tool there and its index, as `reference` states.

Split by who SENDS, as everywhere else. A client asks — so the question
is in `client` — and the daemon answers, so the answer is in `server`.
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
