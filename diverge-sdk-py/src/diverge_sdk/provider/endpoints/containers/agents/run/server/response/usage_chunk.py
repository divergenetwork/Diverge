"""The usage chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import U64, Meta

__all__ = ["UsageChunk", "UsageChunkType"]

UsageChunkType = Literal["usage"]
"""`UsageChunk`'s discriminator."""


class UsageChunk(Model):
    """Token usage.

    Emitted as the loop goes rather than once at the end, so a caller
    watches consumption grow instead of learning it after the fact. Each
    chunk is a DELTA: every field is additive, so a caller that wants a
    running total sums them."""

    type: UsageChunkType = "usage"
    """The discriminator. See `AgenticLoopChunk`."""
    completion_tokens: U64
    """Tokens generated."""
    prompt_tokens: U64
    """Prompt tokens consumed."""
    total_tokens: U64
    """The two above, summed."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """Arbitrary protocol-level metadata, MCP's `_meta` extension bag.

    Same key and same type as the chunks that flatten MCP's types carry,
    so a trace id attached to a content chunk can be attached here too."""
