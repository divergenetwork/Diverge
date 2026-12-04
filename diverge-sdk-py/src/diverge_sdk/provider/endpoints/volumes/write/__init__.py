"""Writing one file into a volume.

A caller names a volume and a destination in it; a provider asks for the
content on a channel of its own, puts the file in place whole, and says
so. A write is two exchanges because only a responder can end a
channel: the provider opens the content channel and the client answers
it, its finish the end of the content. A write takes the volume to
itself: the file lands or it does not, and no container sees the half
between. Split by who SENDS: the destination, the cancel and the content
are in `client`, the answer and the ask for the content in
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
