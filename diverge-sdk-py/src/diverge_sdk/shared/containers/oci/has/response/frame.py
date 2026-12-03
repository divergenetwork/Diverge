"""The byte `0`, or the byte `1` and a name."""

from __future__ import annotations

from diverge_sdk._model import Model

from .error import FrameError

__all__ = ["Frame", "encode", "decode"]


class Frame(Model):
    """Whether the caller holds the image, and under what repository
    path: the byte `0` and nothing after it when it does not; the byte
    `1` followed by the path as UTF-8 when it does.

    The path is a label, and nothing more: a runtime pulls
    `<registry>/<repository>/<name>@<digest>`, and `name` is this, for
    the one pull it is answered for. The provider never stores it and
    identifies nothing by it. A name that is empty is not a name: it
    encodes as not held."""

    name: str | None
    """The repository path the image is held under, or `None` for not
    held."""


def encode(frame: Frame) -> bytes:
    """The frame as its bytes: `0`, or `1` and the name."""
    if not frame.name:
        return b"\x00"
    return b"\x01" + frame.name.encode("utf-8")


def decode(data: bytes) -> Frame:
    """A frame out of its bytes; anything else is a `FrameError`."""
    if not data:
        raise FrameError("empty")
    first = data[0]
    if first == 0:
        if len(data) > 1:
            raise FrameError("trailing")
        return Frame(name=None)
    if first == 1:
        if len(data) == 1:
            raise FrameError("name")
        try:
            return Frame(name=data[1:].decode("utf-8"))
        except UnicodeDecodeError:
            raise FrameError("name") from None
    raise FrameError("byte", first)
