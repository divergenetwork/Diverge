"""A delivered message as its parts."""

from __future__ import annotations

from mcp_types import AudioContent, ContentBlock, EmbeddedResource, ImageContent, ResourceLink, TextContent

from .chunk import AgenticLoopChunk
from .user_audio_content_chunk import UserAudioContentChunk
from .user_image_content_chunk import UserImageContentChunk
from .user_resource_chunk import UserResourceChunk
from .user_resource_link_chunk import UserResourceLinkChunk
from .user_text_content_chunk import UserTextContentChunk

__all__ = ["user_parts"]


def user_parts(key: str, content: list[ContentBlock]) -> list[AgenticLoopChunk]:
    """One chunk per block of a delivered message, in the message's
    order, each under the message's `key`: what every image yields at
    the position a message landed, and first of all for the message a
    run started on.

    A block of a kind this package does not know (MCP's content is
    open-ended) yields nothing: the image refused the message before it
    was taken, so none reaches here."""
    parts: list[AgenticLoopChunk] = []
    for block in content:
        if isinstance(block, TextContent):
            parts.append(
                UserTextContentChunk(key=key, text=block.text, _meta=block.meta, annotations=block.annotations)
            )
        elif isinstance(block, ImageContent):
            parts.append(
                UserImageContentChunk(
                    key=key, data=block.data, mimeType=block.mime_type, _meta=block.meta, annotations=block.annotations
                )
            )
        elif isinstance(block, AudioContent):
            parts.append(
                UserAudioContentChunk(
                    key=key, data=block.data, mimeType=block.mime_type, _meta=block.meta, annotations=block.annotations
                )
            )
        elif isinstance(block, EmbeddedResource):
            parts.append(
                UserResourceChunk(key=key, resource=block.resource, _meta=block.meta, annotations=block.annotations)
            )
        elif isinstance(block, ResourceLink):  # pyright: ignore[reportUnnecessaryIsInstance]
            parts.append(
                UserResourceLinkChunk(
                    key=key,
                    uri=block.uri,
                    name=block.name,
                    title=block.title,
                    description=block.description,
                    mimeType=block.mime_type,
                    size=block.size,
                    icons=block.icons,
                    _meta=block.meta,
                    annotations=block.annotations,
                )
            )
    return parts
