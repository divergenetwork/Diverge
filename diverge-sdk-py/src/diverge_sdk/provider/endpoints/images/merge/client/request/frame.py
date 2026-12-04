"""What a client's request frame carries for an image merge."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from .... import _codec
from .part import Part, read_part, write_part

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Make one image of the platforms of several the caller holds: a new
    image, an index whose entries are exactly the platforms named, each
    the platform's own image as its source holds it.

    1. **Each source is the caller's.** Otherwise `not_found`.
    2. **Each platform taken is held.** Otherwise `platform_not_held`.
    3. **Each platform once.** A platform named by two parts, or twice in
       one, is `platform_repeated`.
    4. **One form.** The index is written the same way whatever the order
       of the request (its entries ordered by platform) so the same
       platforms of the same images are the same digest on every
       provider; a digest the caller owns already is `exists`.

    Postcard after the tag, as the rest of the Store's requests are."""

    images: list[Part]
    """The sources, and what is taken from each. One or more."""


TAG = 18
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def _write(writer: postcard.Writer, frame: Frame) -> None:
    writer.seq(frame.images, write_part)


def _read(reader: postcard.Reader) -> Frame:
    return Frame(images=reader.seq(read_part))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _codec.payload(TAG, frame, _write)


def decode(data: bytes) -> Frame:
    """The tag checked, then the postcard read and each part's platforms
    checked."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _codec.body(rest, _read)
