"""What a server's channel request frame carries for an upload."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none

__all__ = ["Frame"]


class Frame(Model):
    """Send the content of one file.

    What the daemon asks the client for, and the only thing: the bytes
    travel as responses on a channel the daemon opened — one per file of a
    directory, one for a file — and the client answers with the file's
    pieces and finishes. A struct and no tag: one thing to ask for is a
    struct, and the scope says which upload."""

    path: str | None = Field(default=None, exclude_if=is_none)
    """Which file: its path as the request named it, for a directory; absent
    for a file, which has the one."""
