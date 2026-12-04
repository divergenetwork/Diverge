"""The user image content chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import McpAnnotations, Meta

__all__ = ["UserImageContentChunk", "UserImageContentChunkType"]

UserImageContentChunkType = Literal["user_image_content"]
"""`UserImageContentChunk`'s discriminator."""


class UserImageContentChunk(Model):
    """An image of a delivered message.

    One block of the message, whole, at the position the message
    landed: between the tool responses it was folded in behind, or
    opening the next turn when the assistant had already finished, or
    first of all, for the message a run started on. A message's parts
    arrive consecutively, in the message's order, each under its `key`;
    a message is its run of parts under one key. The stream's order is
    the only statement of WHERE; a part is the statement of THAT, and of
    WHICH.

    The payload is MCP's own `ImageContent`, flattened, so what the caller said
    is expressed in the same vocabulary a tool would use to return it
    and the model would use to say it: one content model across the
    whole loop rather than one per direction."""

    type: UserImageContentChunkType = "user_image_content"
    """The discriminator. See `AgenticLoopChunk`."""
    key: str | None = Field(default=None, exclude_if=is_none)
    """The message's key, as its enqueue gave it: what tells one
    message's parts from another's when several are in flight, and
    what credits each to its sender. Absent, the part is of no message
    the run was handed, and is credited to no one: what a program says
    of a message that went into another run than this one. A key the run
    was not handed is read as none."""
    data: str
    """The content's bytes, base64."""
    mime_type: str = Field(alias="mimeType")
    """Its MIME type."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """MCP's `_meta`, of the flattened content."""
    annotations: McpAnnotations | None = Field(default=None, exclude_if=is_none)
    """MCP's annotations, of the flattened content."""
