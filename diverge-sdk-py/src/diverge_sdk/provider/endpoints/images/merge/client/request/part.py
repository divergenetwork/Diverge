"""One source of a merge."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.platform import Some
from diverge_sdk.wire import postcard

from .... import _codec

__all__ = ["Part", "write_part", "read_part"]


class Part(Model):
    """One image a merge takes platforms from, and which. The image is
    one the caller holds, by its digest; the platforms are among the ones
    it holds of it (its `platforms`, not merely the ones its manifest
    names). A source may hold platforms the merge does not take, and two
    sources may hold the same platform: what is taken from each is what
    is named here."""

    digest: str
    """Which image, by its manifest digest, `<algorithm>:<hex>`."""
    platforms: Some
    """The platforms to take from it: one or more, each once, each a
    platform string. A list that is empty does not decode."""


def write_part(writer: postcard.Writer, part: Part) -> None:
    """The part as postcard."""
    writer.string(part.digest)
    _codec.write_strings(writer, part.platforms)


def read_part(reader: postcard.Reader) -> Part:
    """The part, read from postcard."""
    digest = reader.string()
    return Part(digest=digest, platforms=_codec.read_strings(reader))
