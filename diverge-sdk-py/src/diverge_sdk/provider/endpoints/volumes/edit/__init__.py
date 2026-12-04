"""Changing a volume's reserved size, its mode, or both.

A caller names one and states the change. The size and the mode are the
two things about a volume that can be changed. Nothing is changed while
anything holds the volume: an edit takes it to itself, and is refused
when it cannot. Split by who SENDS: the ask is in `client`, the answer
in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
