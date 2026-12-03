"""What a client's channel request frame carries for an API request: its
input, as `shared.containers.api` states it, which is a frontend
request's."""

from __future__ import annotations

from diverge_sdk.shared.containers.frontend.input import (
    CANCELS as CANCELS,
    INPUT as INPUT,
    Body as Body,
    Input as Frame,
    decode as decode,
    encode as encode,
)

__all__ = ["Frame", "INPUT", "Body", "CANCELS", "encode", "decode"]
