"""Changing a remote daemon's record: its description and its address,
and nothing else. What it reaches and as whom — the remote, and our
account there — is its `DaemonId` and never changes; reaching another
daemon is a delete and an add. A connection open to it is left as it
is, and the next is dialled at the address it has then.

Split by who SENDS, as everywhere else. A client asks — so the
question is in `client` — and the daemon answers, so the answer is in
`server`. Neither side holds both halves of the exchange."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server",))
