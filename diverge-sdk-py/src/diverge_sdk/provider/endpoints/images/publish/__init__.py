"""Sending an image out of the Store, to a registry.

A caller names an image it holds, a repository at a registry the
provider lists, the tags to put on it there, and the credential to write
as; the provider sends the image byte for byte, saying each blob it
uploads, and records the reference on the image. Split by who SENDS: the
question is in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
