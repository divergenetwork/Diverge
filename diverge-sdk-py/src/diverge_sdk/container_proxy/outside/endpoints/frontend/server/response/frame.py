"""What the proxy's response frames carry for a frontend request: the
program's answer, as `shared.containers.frontend` states it."""

from __future__ import annotations

from diverge_sdk.shared.containers.frontend.output import (
    Frame as Frame,
    FRAME as FRAME,
    Owned as Owned,
    Head as Head,
    HeadVariant as HeadVariant,
    Body as Body,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Owned", "Head", "HeadVariant", "Body", "ErrorVariant", "encode", "decode"]
