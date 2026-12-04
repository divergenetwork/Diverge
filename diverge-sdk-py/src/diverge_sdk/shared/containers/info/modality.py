"""One kind of content, beside text, an agent may take."""

from __future__ import annotations

from typing import Literal

__all__ = ["Modality", "ORDER"]

Modality = Literal["image", "audio", "file"]
"""One of the kinds of content a `Modalities` answers for, by name.
Snake case on the wire: `"image"`, `"audio"`, `"file"`. Ordered as
declared: image, audio, file (see `ORDER`).

- `image`: an image.
- `audio`: audio.
- `file`: bytes that are neither an image nor audio."""

ORDER: tuple[Modality, ...] = ("image", "audio", "file")
"""The modalities in their declared order, which is how a list of them
is sorted."""
