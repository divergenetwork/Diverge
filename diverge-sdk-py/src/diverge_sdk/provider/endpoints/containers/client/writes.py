"""The writes a scope has started and not yet been asked for."""

from __future__ import annotations

from collections.abc import AsyncIterable
from typing import TypeAlias

__all__ = ["Content", "Writes"]

Content: TypeAlias = bytes | AsyncIterable[bytes]
"""A write's content, as the caller supplied it: the whole of it at once,
or pieces in order as they come. A piece that raises is the failure that
ends them, carried to the provider as an error with the raised error's
words: the Rust's stream of `Result<Bytes, Error>`."""


class Writes:
    """The content of every write this end has opened a `write_path`
    channel for and the provider has not yet asked for, by write id.

    A write is two exchanges: the caller names the path on a channel of
    its own, and the provider opens a channel back asking for the content
    by the id the caller chose. This is where the content waits between
    the two. Ids are minted here, unique among the writes pending on the
    scope, and free again once the content has been taken: a reused id
    after a write has finished is fine, since nothing remembers. One
    event loop is the Rust's lock: `register` and `take` never wait."""

    __slots__ = ("_next", "_content")

    def __init__(self) -> None:
        self._next = 0
        self._content: dict[int, Content] = {}

    @property
    def pending(self) -> int:
        """How many are pending."""
        return len(self._content)

    def register(self, content: Content) -> int:
        """Keep `content` until the provider asks for it, under a fresh
        id."""
        write_id = self._next
        while write_id in self._content:
            write_id = (write_id + 1) & 0xFFFF_FFFF
        self._next = (write_id + 1) & 0xFFFF_FFFF
        self._content[write_id] = content
        return write_id

    def take(self, write_id: int) -> Content | None:
        """The content under `write_id`, if the provider's ask names a
        write this end started; taken, so a second ask finds nothing."""
        return self._content.pop(write_id, None)

    def __repr__(self) -> str:
        return f"Writes(pending={len(self._content)})"
