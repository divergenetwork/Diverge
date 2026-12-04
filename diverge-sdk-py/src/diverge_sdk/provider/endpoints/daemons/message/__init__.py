"""Sending one message to one identity, and learning its fate.

One question and one answer, as `daemons.connect` is a request with a
body: the receiver's identity and the message. The answer comes when the
fate is known (the receiver's reader took the message, the receiver is
not listening, or the sender is over its rate) and the scope finishes
after it. The caller may cancel: the scope ends where the cancel
arrives, with the finish alone, and nothing says whether the receiver
had taken the message. A connection holds at most one message open. Any
connected identity may send, announced or not and listening or not, and
the provider's rate limit applies to every send.

Split by who SENDS, as everywhere else: the question and the cancel are
in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
