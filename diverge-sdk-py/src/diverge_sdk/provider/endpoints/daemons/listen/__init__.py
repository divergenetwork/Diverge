"""Listening for the messages sent to the caller, and keeping the scope
open.

One question with no parameters, and a stream kept open, shaped as
`daemons.list`: every message a `message` names the caller's identity
in, one response each, in the order the provider queued them, until the
caller cancels. A connection holds at most one listen scope open, and an
identity at most one on the provider as a whole. Any connected identity
may listen: a listen does not require the caller to be listed, and is
independent of its `announce`.

Split by who SENDS, as everywhere else: the question and the cancel are
in `client`, the messages in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
