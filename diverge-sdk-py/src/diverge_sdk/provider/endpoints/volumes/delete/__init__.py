"""Destroying a volume.

A caller names one and it stops existing. The counterpart to `create`,
and the only thing that ends a volume: no scope closing or connection
dropping ever will. Split by who SENDS: the ask is in `client`, the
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
