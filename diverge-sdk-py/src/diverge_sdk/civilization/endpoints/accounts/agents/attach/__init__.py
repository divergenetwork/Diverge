"""Attaching a tool to an agent an account holds.

One request, one answer. A client names the agent and a tool; the civilization
attaches the tool, so that a connect for the agent may name it, and the
tool is had for as long as it is attached. Attaching holds no lazy tool
running. A tool attached already is attached still, and is not a
failure. Or the civilization answers that the account holds no such agent,
that no tool is the one named, forbidden, or that it failed, and the
scope finishes.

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
