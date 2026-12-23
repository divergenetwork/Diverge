"""Detaching a tool from an agent an account holds.

One request, one answer. A client names the agent and a tool; the civilization
detaches the tool and ends every connect held for the agent on it. A
tool a connect for the agent holds is not detached: the civilization says so
with a variant of its own. A tool not attached is detached already, and
is not a failure. Or the civilization answers that the account holds no such
agent, forbidden, or that it failed, and the scope finishes.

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
