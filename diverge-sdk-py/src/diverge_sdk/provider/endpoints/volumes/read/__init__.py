"""Reading one file out of a volume.

A caller names a volume and a file in it; a provider streams the file's
bytes back and finishes. A read takes the volume to itself, so the bytes
are the file as it is, with nobody writing underneath. One file, never a
directory: what a volume holds is what a `filetree` says. Split by who
SENDS: the ask and the cancel are in `client`, the answer in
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
