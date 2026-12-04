"""One command, run in the container."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.shared import error as shared_error

from .....client.answered.answered import Item, Refusal
from .....client.streams.channel_stream import ChannelStream
from ...server.channel_response.exec import frame as exec_response

__all__ = ["Exec", "ExecStream"]


def Exec(payload: bytes) -> Item[exec_response.Owned] | Refusal[shared_error.Error]:
    """How an exec channel's responses are read: every frame of the
    command's stream an item, its error among them, and the finish the
    end."""
    return Item(exec_response.decode(payload))


ExecStream: TypeAlias = ChannelStream[exec_response.Owned, shared_error.Error]
"""A command's stream, as the provider relays it."""
