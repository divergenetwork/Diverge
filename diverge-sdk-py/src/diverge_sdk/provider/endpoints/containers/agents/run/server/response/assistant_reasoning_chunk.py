"""The assistant reasoning chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import McpAnnotations, Meta
from .logprobs import Logprob

__all__ = ["AssistantReasoningChunk", "AssistantReasoningChunkType"]

AssistantReasoningChunkType = Literal["assistant_reasoning"]
"""`AssistantReasoningChunk`'s discriminator."""


class AssistantReasoningChunk(Model):
    """The model's reasoning.

    A DELTA, like `AssistantTextContentChunk`: fragments arrive and a
    caller concatenates them.

    The payload is MCP's `TextContent`, not a bare string. Same
    vocabulary as ordinary content, so nothing here needs its own
    handling, and `_meta` and `annotations` come along, which a string
    has nowhere to put. Structurally identical to the text and refusal
    chunks, and that is fine precisely because the `type` constants
    differ: the union decides on the discriminator, never on shape."""

    type: AssistantReasoningChunkType = "assistant_reasoning"
    """The discriminator. See `AgenticLoopChunk`."""
    parent_tool_call_id: str | None = Field(default=None, exclude_if=is_none)
    """The tool call whose sub-agent produced this chunk; absent on the
    main thread. A nested sub-agent names its IMMEDIATE spawning call,
    so depth is a chain of ids a caller can follow."""
    logprobs: list[Logprob] | None = Field(default=None, exclude_if=is_none)
    """Per-token log probabilities for this fragment, when requested.

    Scoped to THIS chunk's tokens, not the turn's: each delta carries the
    probabilities for the text it delivers, so a caller that
    concatenates the text can concatenate these alongside it and keep
    them aligned."""
    text: str
    """The text, MCP's `TextContent`'s, flattened in."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """MCP's `_meta`, of the flattened content."""
    annotations: McpAnnotations | None = Field(default=None, exclude_if=is_none)
    """MCP's annotations, of the flattened content."""

    def push(self, other: AssistantReasoningChunk) -> None:
        """Merge the fragment that arrived directly behind this one: the
        text concatenates, the log probabilities append. What else the
        other fragment carried (its `_meta`, its annotations) is
        dropped in favour of this chunk's own; fragments of one run say
        the same things there."""
        self.text += other.text
        if other.logprobs is not None:
            self.logprobs = other.logprobs if self.logprobs is None else [*self.logprobs, *other.logprobs]
