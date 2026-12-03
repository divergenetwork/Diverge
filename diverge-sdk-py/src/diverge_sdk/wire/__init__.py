"""What every protocol is spoken over: one WebSocket, nine-byte frames,
scopes and channels, credits and cancels, the handshake, and how a
type becomes a payload's bytes and comes back out."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        decode as decode,
        encode as encode,
        postcard as postcard,
    )

__getattr__, __dir__ = submodules(__name__, ('decode', 'encode', 'postcard', ))
