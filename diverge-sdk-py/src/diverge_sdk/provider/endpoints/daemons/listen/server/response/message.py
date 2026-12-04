"""One message sent to the caller."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.shared.identity import Identity

__all__ = ["Message"]


class Message(Model):
    """A message another connected identity sent the caller: who sent it,
    as the provider authorized the sender, and the body as the sender
    wrote it. The provider reads none of the body: it is bytes, and what
    they mean is the two ends' to agree."""

    from_: Identity = Field(alias="from")
    """The sender, as the provider authorized its connection."""
    body: bytes
    """The message, as the sender's request carried it."""
