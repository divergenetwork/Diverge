"""How large a volume may be made.

One question with no parameters, and one number: the largest size, in
bytes, the provider can reserve for a new volume of this caller, as of
now. The largest volume, not the sum of the room: a volume lives in one
place. It reserves nothing: a `create` sized by it may still be
answered `insufficient_capacity`, and that answer is the one that
counts. Split by who SENDS: the question is in `client`, the answer in
`server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
