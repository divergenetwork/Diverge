"""How far a volume may grow.

A caller names a volume and gets one number: how many bytes, as of now,
its size could be increased by. Headroom, not a size: an `edit` states
an absolute size, so a caller adds this to the volume's `bytes`. It
reserves nothing. Split by who SENDS: the question is in `client`, the
answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
