"""What the arguments may be: the image's own word."""

from __future__ import annotations

from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.info.document import Document
from diverge_sdk.shared.containers.info.limit import MAX_BYTES
from diverge_sdk.shared.containers.info.response import frame as info

from .answered import Item, Refusal

__all__ = ["Info"]


def Info(payload: bytes) -> Item[Document | None] | Refusal[shared_error.Error]:
    """The image's `/.diverge/DIVERGE.md`, parsed, once (`None` when the
    image ships none, which is a fact about the image and not a refusal)
    or the provider's refusal: the file could not be read, is not a
    document, or is larger than `MAX_BYTES`, which is refused in this
    side's own words, of kind `info`."""
    answer = info.decode(payload)
    if isinstance(answer, info.InfoVariant):
        return Item(answer.info)
    if isinstance(answer, info.ErrorVariant):
        return Refusal(answer.error)
    if answer == "missing":
        return Item(None)
    too_large: shared_error.Error = {"kind": "info", "error": f"the image's document is larger than {MAX_BYTES} bytes"}
    return Refusal(too_large)
