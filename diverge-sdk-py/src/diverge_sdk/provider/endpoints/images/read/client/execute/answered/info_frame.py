"""The document's answer, read whole."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.info.response import frame as response

from ......containers.client.answered.answered import Item, Refusal

__all__ = ["InfoFrame"]


def InfoFrame(payload: bytes) -> Item[response.Frame] | Refusal[Never]:  # noqa: N802 - the Rust's marker
    """The one frame of an info channel, whole: the document, that the
    image ships none, an error, or that the file is too large. It has no
    refusal: each of the four is an answer. `containers.client.answered.Info`
    reads the same frame for a caller that wants the document or its
    absence and takes the rest as a refusal."""
    return Item(response.decode(payload))
