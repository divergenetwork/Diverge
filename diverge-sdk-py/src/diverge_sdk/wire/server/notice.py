"""What a scope tells the session that the session cannot see.

The Rust's `Notice` is a queue from the scopes back to the session; in
one event loop it is these calls, made on the session directly, in the
order the scope makes them. Not public, as the Rust's is not: a session
makes both ends of it.
"""

from __future__ import annotations

from typing import Protocol

from ..credit import Outbox, Receiver

__all__ = ["Notice", "Minter"]


class Notice(Protocol):
    """What one scope's handle tells its session, and how it writes."""

    def write(self, data: bytes) -> None:
        """One whole frame onto the connection; a write that fails is the
        connection gone, and is dropped."""
        ...

    @property
    def outbox(self) -> Outbox:
        """Where this end's readers post the credits they owe."""
        ...

    def register(self, channel: int, receiver: Receiver[bytes]) -> None:
        """Somewhere to put the client's answer on channel `channel`,
        arranged before it is asked for; ended at once where the scope
        is gone."""
        ...

    def closed(self) -> None:
        """The scope is over, as far as its handle is concerned: its
        inbox is closed."""
        ...

    def answered(self, channel: int) -> None:
        """This end finished its answer on the client's channel
        `channel`: that answer's window is done with."""
        ...


class Minter:
    """Everything it takes to hand out a channel number in one scope:
    where the next one comes from, and which are spoken for.

    1. The counter starts at `0` and pre-increments, so the first channel
       is `1`: channel `0` is the scope's own stream.
    2. It counts up and steps over anything spoken for, wrapping at the
       top rather than stopping there.
    3. A number is free again only once the client FINISHED its answer on
       it, and never when a reader let go of the channel: the client was
       never told that, so a number freed on it could route the old
       channel's late frames into a new one."""

    __slots__ = ("_counter", "_channels")

    def __init__(self) -> None:
        self._counter = 0
        self._channels: set[int] = set()

    def mint(self) -> int:
        """Take the next free channel number, and claim it."""
        while True:
            self._counter = 1 if self._counter >= 0xFFFF_FFFF else self._counter + 1
            if self._counter not in self._channels:
                self._channels.add(self._counter)
                return self._counter

    def free(self, channel: int) -> None:
        """The client finished its answer on `channel`: the number is
        free (rule 3)."""
        self._channels.discard(channel)
