"""One message sent to the daemon, as a listener reads it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.shared.base64 import Base64
from diverge_sdk.shared.identity import Identity

__all__ = ["Message"]


class Message(Model):
    """A message sent to the daemon's identity at one of its providers: the
    provider it came through, who sent it, and what it says.

    The body is bytes and nothing else: neither the daemon nor the
    provider reads it, and neither prescribes a format for it. As JSON —
    for a client that prints what the daemon answered — the body is
    standard base64."""

    provider: Identity
    """The provider the message came through, by its identity."""
    from_: Identity = Field(alias="from")
    """The identity of the sending connection at that provider, as the
    provider authorized it."""
    body: Base64
    """The body, exactly as the send carried it."""
