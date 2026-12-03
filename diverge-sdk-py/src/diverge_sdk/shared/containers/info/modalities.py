"""Which kinds of content, beside text, an agent takes."""

from __future__ import annotations

from collections.abc import Iterable

from mcp_types import AudioContent, BlobResourceContents, ContentBlock, EmbeddedResource, ImageContent
from pydantic import StrictBool

from diverge_sdk._model import Strict

from .modality import ORDER, Modality

__all__ = ["Modalities"]


class Modalities(Strict):
    """The kinds of content an agent's program takes beside text, each
    said outright: three members, all required, and no other.

    Text is not among them: every agent takes text, and there is
    nothing to say. A resource link is not among them either: it is a
    name and an address, which an agent is handed as text."""

    model_config = {**Strict.model_config, "frozen": True}

    image: StrictBool
    """Whether it takes an image: an MCP image block."""
    audio: StrictBool
    """Whether it takes audio: an MCP audio block."""
    file: StrictBool
    """Whether it takes a file: an MCP embedded resource whose contents
    are bytes and are neither an image nor audio."""

    def takes(self, modality: Modality) -> bool:
        """Whether this takes `modality`."""
        return self.image if modality == "image" else self.audio if modality == "audio" else self.file

    def lacking(self, content: Iterable[ContentBlock]) -> list[Modality]:
        """The modalities `content` carries that this does not take:
        empty when it takes all of it. The rules:

        1. Text and a resource link carry none: every agent takes text,
           and a link is a name and an address.
        2. An image block carries `image`; an audio block carries
           `audio`.
        3. An embedded resource whose contents are text carries none.
           One whose contents are bytes carries `image` when its media
           type begins `image/`, `audio` when it begins `audio/`, and
           `file` otherwise, a resource that states no media type
           included.
        4. A block, or a resource's contents, of a kind this package
           does not know carries none: what becomes of it is the agent's
           program's to say.
        5. Each modality not taken is listed once, in the order image,
           audio, file, however many blocks carry it."""
        return self.lacking_among(content)

    def lacking_among(self, content: Iterable[ContentBlock]) -> list[Modality]:
        """`lacking`, over blocks from more than one list: the same
        rules, every block held alike."""
        found: set[Modality] = set()
        for block in content:
            modality = _carried(block)
            if modality is not None and not self.takes(modality):
                found.add(modality)
        # Rule 5.
        return [modality for modality in ORDER if modality in found]


def _carried(block: ContentBlock) -> Modality | None:
    """Rules 1 to 4: the modality one block carries, if any."""
    if isinstance(block, ImageContent):
        return "image"
    if isinstance(block, AudioContent):
        return "audio"
    if isinstance(block, EmbeddedResource) and isinstance(block.resource, BlobResourceContents):
        media = block.resource.mime_type or ""
        if media.startswith("image/"):
            return "image"
        if media.startswith("audio/"):
            return "audio"
        return "file"
    return None
