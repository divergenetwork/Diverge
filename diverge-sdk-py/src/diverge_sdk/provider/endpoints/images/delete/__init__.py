"""Destroying one image in the caller's Store, or some of its platforms.

A caller names an image by its digest and it is gone, with the room it
took given back to the Store; or a running container of the caller runs
it, and it stays: `in_use` is an answer, not an error. Split by who
SENDS: the question is in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
