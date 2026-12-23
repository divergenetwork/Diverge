"""Putting tags on an agent an account holds.

One request, one answer. A tag the agent held already is held still, and
is not a failure.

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
