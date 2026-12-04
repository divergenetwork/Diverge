"""A message's fate."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.enqueue.response import frame as enqueue

from .answered import Item, Refusal

__all__ = ["Enqueue"]


def Enqueue(payload: bytes) -> Item[enqueue.Frame] | Refusal[Never]:
    """The fate of an enqueued message, whole (delivered, or the error)
    whenever it is known. The frame is the answer, its error included:
    nothing refuses an enqueue, it is only fated."""
    return Item(enqueue.decode(payload))
