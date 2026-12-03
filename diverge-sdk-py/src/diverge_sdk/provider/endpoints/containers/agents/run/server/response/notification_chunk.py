"""The notification chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.error import JsonValue

from ._mcp import Meta

__all__ = ["NotificationChunk", "NotificationChunkType"]

NotificationChunkType = Literal["notification"]
"""`NotificationChunk`'s discriminator."""


class NotificationChunk(Model):
    """Something the loop has to say that is not part of its output.

    A warning, a retry, a degraded mode, a failure: anything a provider
    wants a caller to know about the run itself rather than about what
    the agent produced.

    In-band rather than a transport signal, because a loop keeps going
    after most of these and can fail after producing output. Ending the
    stream without saying why would leave a caller holding a partial
    result and no way to tell it apart from a complete one.

    Whether it is fatal is a field, not a type: `is_fatal` says which. A
    caller that only cares whether the run survived reads one boolean; a
    caller that wants the whole commentary reads every one of these and
    decides for itself."""

    type: NotificationChunkType = "notification"
    """The discriminator. See `AgenticLoopChunk`."""
    is_fatal: bool
    """Whether the run ends here.

    `True` is the loop saying it is over and this is why. `False` is it
    saying something and carrying on: a warning, a retry, a degraded
    mode, a failure it recovered from. Nothing here says what a provider
    must send either way."""
    message: JsonValue
    """The message or details, as an arbitrary JSON value: providers
    report failures in shapes we do not get to dictate, and flattening
    one into a string would discard the structure a caller needs to act
    on it."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """Arbitrary protocol-level metadata, MCP's `_meta` extension bag."""
