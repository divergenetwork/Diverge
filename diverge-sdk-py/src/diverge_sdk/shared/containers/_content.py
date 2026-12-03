"""MCP's content blocks inside this package's models.

A member that holds MCP content (a message's, a decision's) holds it as
`mcp_types` states it, written by alias and with no `None` member, as
rmcp skips its own: `ContentBlocks` is that member's type.
"""

from __future__ import annotations

from typing import Annotated, Any

from mcp_types import ContentBlock
from pydantic import PlainSerializer, SerializationInfo, TypeAdapter

__all__ = ["ContentBlocks", "CONTENT_BLOCKS"]

CONTENT_BLOCKS: TypeAdapter[list[ContentBlock]] = TypeAdapter(list[ContentBlock])


def _dump(value: list[ContentBlock], info: SerializationInfo) -> Any:
    return CONTENT_BLOCKS.dump_python(value, mode=info.mode, by_alias=True, exclude_none=True)


ContentBlocks = Annotated[list[ContentBlock], PlainSerializer(_dump)]
"""MCP content blocks, in order, each as MCP states it: written by
alias, with no `null` member."""
