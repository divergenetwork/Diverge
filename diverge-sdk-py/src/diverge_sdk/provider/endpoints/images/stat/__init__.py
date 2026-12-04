"""Examining one image in the caller's Store.

`list` says which images exist; this says what one was built from. A
caller names an image by its digest and gets the stat: what a listing
says of it, and the Containerfile it was built from, or none for an
image it pushed or merged. Split by who SENDS: the question is in
`client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
