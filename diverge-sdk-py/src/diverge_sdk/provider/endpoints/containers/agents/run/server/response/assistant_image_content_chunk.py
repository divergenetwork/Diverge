"""The assistant image content chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import McpAnnotations, Meta

__all__ = ["AssistantImageContentChunk", "AssistantImageContentChunkType"]

AssistantImageContentChunkType = Literal["assistant_image_content"]
"""`AssistantImageContentChunk`'s discriminator."""


class AssistantImageContentChunk(Model):
    """An image from the model.

    Whole, not a delta: an image is base64 data with a MIME type, and
    half of one is nothing.

    The payload is MCP's own `ImageContent`, flattened, so the content
    the model produced is expressed in the same vocabulary a tool would
    use to return it: one content model across the whole loop rather
    than one per direction."""

    type: AssistantImageContentChunkType = "assistant_image_content"
    """The discriminator. See `AgenticLoopChunk`."""
    parent_tool_call_id: str | None = Field(default=None, exclude_if=is_none)
    """The tool call whose sub-agent produced this chunk; absent on the
    main thread. A nested sub-agent names its IMMEDIATE spawning call,
    so depth is a chain of ids a caller can follow."""
    data: str
    """The content's bytes, base64."""
    mime_type: str = Field(alias="mimeType")
    """Its MIME type."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """MCP's `_meta`, of the flattened content."""
    annotations: McpAnnotations | None = Field(default=None, exclude_if=is_none)
    """MCP's annotations, of the flattened content."""
