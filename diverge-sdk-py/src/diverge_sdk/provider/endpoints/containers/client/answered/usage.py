"""How much a container is using."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.usage.response import frame as usage

from .answered import Item, Refusal

__all__ = ["Usage"]


def Usage(payload: bytes) -> Item[usage.Frame] | Refusal[Never]:
    """The provider's one answer to a container's memory or disk asked
    for, whole: the count, unsupported, or why it could not be taken. The
    frame is the answer, unsupported and its error included: nothing
    refuses the ask apart from what it says."""
    return Item(usage.decode(payload))
