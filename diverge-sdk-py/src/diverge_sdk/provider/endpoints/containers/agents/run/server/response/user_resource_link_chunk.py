"""The user resource link chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import Icons, McpAnnotations, Meta, U64

__all__ = ["UserResourceLinkChunk", "UserResourceLinkChunkType"]

UserResourceLinkChunkType = Literal["user_resource_link"]
"""`UserResourceLinkChunk`'s discriminator."""


class UserResourceLinkChunk(Model):
    """A resource link of a delivered message.

    One block of the message, whole, at the position the message
    landed: between the tool responses it was folded in behind, or
    opening the next turn when the assistant had already finished, or
    first of all, for the message a run started on. A message's parts
    arrive consecutively, in the message's order, each under its `key`;
    a message is its run of parts under one key. The stream's order is
    the only statement of WHERE; a part is the statement of THAT, and of
    WHICH.

    The payload is MCP's own `Resource`, flattened, so what the caller
    said is expressed in the same vocabulary a tool would use to return
    it and the model would use to say it: one content model across the
    whole loop rather than one per direction."""

    type: UserResourceLinkChunkType = "user_resource_link"
    """The discriminator. See `AgenticLoopChunk`."""
    key: str | None = Field(default=None, exclude_if=is_none)
    """The message's key, as its enqueue gave it: what tells one
    message's parts from another's when several are in flight, and
    what credits each to its sender. Absent, the part is of no message
    the run was handed, and is credited to no one: what a program says
    of a message that went into another run than this one. A key the run
    was not handed is read as none."""
    uri: str
    """The resource's URI."""
    name: str
    """Its name."""
    title: str | None = Field(default=None, exclude_if=is_none)
    """A title for people."""
    description: str | None = Field(default=None, exclude_if=is_none)
    """What it is."""
    mime_type: str | None = Field(default=None, alias="mimeType", exclude_if=is_none)
    """Its MIME type."""
    size: U64 | None = Field(default=None, exclude_if=is_none)
    """Its size in bytes."""
    icons: Icons | None = Field(default=None, exclude_if=is_none)
    """Icons for it."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """MCP's `_meta`, of the flattened content."""
    annotations: McpAnnotations | None = Field(default=None, exclude_if=is_none)
    """MCP's annotations, of the flattened content."""
