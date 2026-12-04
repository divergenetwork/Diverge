"""How much a provider relays between the identities connected to it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Strict

__all__ = ["MessagesCapabilities"]


class MessagesCapabilities(Strict):
    """The rate at which a provider relays messages: at most `messages`
    sends per sending identity in a fixed window of `seconds`. Both are
    required and at least `1`: there is no unlimited provider, and a
    provider that relays none states no object at all. It governs
    `daemons.listen` and `daemons.message` together."""

    messages: int = Field(ge=1, le=0xFFFFFFFF)
    """The most sends one identity makes in one window."""
    seconds: int = Field(ge=1, le=0xFFFFFFFF)
    """How long one window is, in seconds."""
