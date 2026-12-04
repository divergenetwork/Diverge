"""MCP's pieces inside a chunk, written as rmcp writes them.

Private to `response`. A chunk flattens one of MCP's content types, or
a tool's result, into itself; the members it carries of MCP's own (the
annotations, an embedded resource's contents, a link's icons) are
written by alias, with no `None` member, and in rmcp's member order,
which is the order the Rust writes."""

from __future__ import annotations

from typing import Annotated, Any

from mcp_types import Annotations, BlobResourceContents, Icon, TextResourceContents
from pydantic import Field, PlainSerializer

from diverge_sdk.shared.error import JsonValue
from diverge_sdk.shared.mcp._json import plain

__all__ = ["Meta", "McpAnnotations", "ResourceContents", "Icons", "U64", "ordered"]

U64 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]

Meta = dict[str, JsonValue]
"""MCP's `_meta` extension bag: an open object, every value kept as it
is."""


def ordered(value: dict[str, Any], order: tuple[str, ...]) -> dict[str, Any]:
    """`value`'s members in `order`, any member it does not name after,
    as they were."""
    out = {key: value[key] for key in order if key in value}
    out.update((key, item) for key, item in value.items() if key not in out)
    return out


def _annotations(value: Annotations) -> Any:
    return ordered(plain(value), ("audience", "priority", "lastModified"))


def _contents(value: TextResourceContents | BlobResourceContents) -> Any:
    return ordered(plain(value), ("uri", "mimeType", "text", "blob", "_meta"))


def _icons(value: list[Icon]) -> Any:
    return [ordered(plain(icon), ("src", "mimeType", "sizes", "theme")) for icon in value]


McpAnnotations = Annotated[Annotations, PlainSerializer(_annotations)]
"""MCP's annotations: audience, priority, last modified."""

ResourceContents = Annotated[TextResourceContents | BlobResourceContents, PlainSerializer(_contents)]
"""An embedded resource's contents: text or a blob, with its URI."""

Icons = Annotated[list[Icon], PlainSerializer(_icons)]
"""A resource link's icons."""
