"""What a server's response frame carries on a enqueue channel.

The enqueued message's fate. See
`shared.containers.enqueue.response.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.enqueue.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
