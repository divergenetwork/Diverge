"""MCP's content blocks inside this package's models.

A member that holds MCP content (a message's, a decision's) holds it as
`mcp_types` states it, written by alias and with no `None` member, as
rmcp skips its own, and with each object's members in the order rmcp
declares them, which is the order the Rust writes: `ContentBlocks` is
that member's type.
"""

from __future__ import annotations

from typing import Annotated, Any, cast

from mcp_types import ContentBlock
from pydantic import PlainSerializer, SerializationInfo, TypeAdapter

__all__ = ["ContentBlocks", "CONTENT_BLOCKS", "rmcp_order"]

CONTENT_BLOCKS: TypeAdapter[list[ContentBlock]] = TypeAdapter(list[ContentBlock])

_BLOCK_ORDER: dict[str, tuple[str, ...]] = {
    "text": ("type", "text", "_meta", "annotations"),
    "image": ("type", "data", "mimeType", "_meta", "annotations"),
    "audio": ("type", "data", "mimeType", "_meta", "annotations"),
    "resource": ("type", "resource", "_meta", "annotations"),
    "resource_link": (
        "type", "uri", "name", "title", "description", "mimeType", "size", "icons", "_meta", "annotations",
    ),
}
"""Each block's members in rmcp's order: `type` first, as an internally
tagged enum writes it, then the variant's own, `_meta` before
`annotations`."""

_CONTENTS_ORDER = ("uri", "mimeType", "text", "blob", "_meta")
"""A resource's contents' members in rmcp's order."""

_ANNOTATIONS_ORDER = ("audience", "priority", "lastModified")
"""Annotations' members in rmcp's order."""


def _ordered(value: dict[str, Any], order: tuple[str, ...]) -> dict[str, Any]:
    """`value`'s members in `order`, any member it does not name after,
    as they were."""
    out = {key: value[key] for key in order if key in value}
    out.update((key, item) for key, item in value.items() if key not in out)
    return out


def rmcp_order(block: dict[str, Any]) -> dict[str, Any]:
    """One content block's JSON with its members, and its resource's and
    its annotations', in the order rmcp writes them."""
    order = _BLOCK_ORDER.get(block.get("type", ""), ())
    out = _ordered(block, order)
    if isinstance(out.get("resource"), dict):
        out["resource"] = _ordered(cast("dict[str, Any]", out["resource"]), _CONTENTS_ORDER)
    if isinstance(out.get("annotations"), dict):
        out["annotations"] = _ordered(cast("dict[str, Any]", out["annotations"]), _ANNOTATIONS_ORDER)
    return out


def _dump(value: list[ContentBlock], info: SerializationInfo) -> Any:
    blocks = CONTENT_BLOCKS.dump_python(
        value, mode="json" if info.mode == "json" else "python", by_alias=True, exclude_none=True
    )
    return [rmcp_order(block) for block in blocks]


ContentBlocks = Annotated[list[ContentBlock], PlainSerializer(_dump)]
"""MCP content blocks, in order, each as MCP states it: written by
alias, with no `null` member, in rmcp's member order."""
