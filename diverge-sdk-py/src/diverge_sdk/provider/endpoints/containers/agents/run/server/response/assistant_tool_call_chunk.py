"""The assistant tool call chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ._mcp import Meta

__all__ = ["AssistantToolCallChunk", "AssistantToolCallChunkType"]

AssistantToolCallChunkType = Literal["assistant_tool_call"]
"""`AssistantToolCallChunk`'s discriminator."""


class AssistantToolCallChunk(Model):
    """The model calling a tool.

    A delta, like the text chunks around it. Providers stream tool
    arguments in fragments, and this chunk carries them as they come:
    consecutive tool call chunks bearing the same `id` continue one call,
    their `arguments` concatenating in the order sent; a chunk with a new
    `id` is a new call. The concatenation is the call's arguments as JSON
    text, complete only when the last fragment has arrived.

    The fields are this chunk's own, spelled bare: they no longer ride
    MCP's `CallToolRequestParams`, which is what made a delta form
    possible: a fragment of a JSON object is not a JSON object, but a
    fragment of a string is a string."""

    type: AssistantToolCallChunkType = "assistant_tool_call"
    """The discriminator. See `AgenticLoopChunk`."""
    parent_tool_call_id: str | None = Field(default=None, exclude_if=is_none)
    """The tool call whose sub-agent produced this chunk; absent on the
    main thread. A nested sub-agent names its IMMEDIATE spawning call,
    so depth is a chain of ids a caller can follow."""
    id: str
    """This call's id, which its `ToolResponseChunk` echoes back.

    Ours, not MCP's: in MCP the JSON-RPC envelope correlates a request
    with its response, and a stream has no envelope."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """Protocol-level metadata for the call: MCP's request `_meta`."""
    name: str
    """The name of the tool to call."""
    arguments: str | None = Field(default=None, exclude_if=is_none)
    """One fragment of the call's arguments: JSON text, complete only
    once every fragment with this `id` has been concatenated. Matches
    the tool's input schema when whole."""

    def push(self, other: AssistantToolCallChunk) -> None:
        """Merge the fragment that continued this call (same `id`, the
        caller checks) by appending its piece of the arguments. What else
        the fragment carried says nothing new about a call it is the
        continuation of, and is dropped."""
        if other.arguments is not None:
            self.arguments = other.arguments if self.arguments is None else self.arguments + other.arguments
