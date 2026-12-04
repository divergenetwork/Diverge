"""What a client asks the provider for on a volume FUSE serve."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.container_proxy.outside.endpoints.fuse.mount.server import channel_request as mount
from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError

__all__ = ["Frame", "FRAME", "Ask", "CANCEL", "FILETREE", "CANCELS", "encode", "decode"]


class Ask(Strict):
    """One of the nine FUSE asks, as a container proxy's mount asks it of
    its server (`container_proxy.outside.endpoints.fuse.mount`), with no
    mount id: the scope is the volume. Its own tag leads the payload
    (`0` to `8`), and the provider answers on the channel with the
    matching `server.channel_response`."""

    ask: mount.Frame


Frame = Ask | Literal["cancel"] | Literal["filetree"]
"""What a client asks the provider for while a FUSE serve is open: an
`ask`, answered from the volume; `cancel`, tag `9`, which ends the
scope (the provider lets go of the volume and finishes); or
`filetree`, tag `10`, which opens a stream of the volume's tree as
served: a snapshot, then every change the serve makes, until the
scope ends. The tags `9` and `10` sit after the nine asks', so one
leading byte tells all of them apart."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CANCEL = 9
"""Tag for `cancel`."""
FILETREE = 10
"""Tag for `filetree`."""

CANCELS: cancel.Cancels = cancel.scope(CANCEL)
"""What the request says of cancels: `cancel` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """An ask as the mount's own frame encodes it; `cancel` and
    `filetree` one byte each."""
    if isinstance(frame, Ask):
        return mount.encode(frame.ask)
    return bytes((CANCEL if frame == "cancel" else FILETREE,))


def decode(data: bytes) -> Frame:
    """A channel request out of its payload: the two of this scope's own
    by their tag, anything else an ask, decoded as the mount's."""
    if not data:
        raise DecodeError("empty")
    if data[0] == CANCEL:
        return "cancel"
    if data[0] == FILETREE:
        return "filetree"
    return Ask(ask=mount.decode(data))
