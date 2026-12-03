"""One standalone tool of the caller's, named either way."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict

__all__ = ["Tool", "TOOL", "ToolName", "ToolTemplateIndex"]


class ToolName(Strict):
    """By name: `{"name":...}`. The Rust's `Tool::Name`."""

    name: str
    """The tool's name, as its create gave it. A tool given none is not
    reached this way."""


class ToolTemplateIndex(Strict):
    """By template and index: `{"template":...,"index":...}`. The Rust's
    `Tool::TemplateIndex`."""

    template: str
    """The template the tool was made from, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The tool's number among all tools of the caller's ever made from
    that template, as its list item carries it."""


Tool = Annotated[ToolName | ToolTemplateIndex, Field(union_mode="left_to_right")]
"""One standalone tool of the caller's: by its name, or by its template
and its index. See `reference` for which names what. Untagged JSON, one
object either way; an object with members of both variants does not
validate. A dependency tool is neither (see `Dependency`), and neither
is a connected tool (see `ConnectedStandaloneTool`, whose `tool` is one
of these as the other daemon reads it)."""

TOOL: TypeAdapter[ToolName | ToolTemplateIndex] = TypeAdapter(Tool)
