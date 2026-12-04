"""What a client's request frame carries for an image build."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.platform import Some
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from .... import _codec
from .context import Context, read_context, write_context

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Build an image on the provider, from a Containerfile, into the
    caller's Store.

    What the build produces is named by its manifest digest, and by
    nothing the caller chose; a digest the caller already owns adds
    nothing and answers `exists`. The Containerfile is the whole recipe:
    what it may `FROM` is what the provider can obtain, and what it may
    `COPY` is the context, or nothing.

    The provider's build tool says things as it goes: zero or more
    `output` lines, then exactly one of `built`, `exists`,
    `insufficient_capacity`, `context_held`, `unsupported`,
    `platform_unsupported` and `error`. Postcard after the tag, as the
    rest of the Store's requests are."""

    containerfile: str
    """The Containerfile, verbatim."""
    context: Context | None
    """The directory of one of the caller's volumes that is the build's
    context and working directory, or none. One postcard byte, `0` for
    none and `1` followed by the context."""
    platforms: Some
    """The platforms to build for: one or more, each once, each a
    platform string. One builds an image for it; several build an index
    over them."""


TAG = 16
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def _write(writer: postcard.Writer, frame: Frame) -> None:
    writer.string(frame.containerfile)
    writer.option(frame.context, write_context)
    _codec.write_strings(writer, frame.platforms)


def _read(reader: postcard.Reader) -> Frame:
    containerfile = reader.string()
    context = reader.option(read_context)
    return Frame(containerfile=containerfile, context=context, platforms=_codec.read_strings(reader))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _codec.payload(TAG, frame, _write)


def decode(data: bytes) -> Frame:
    """The tag checked, then the postcard read and its platforms
    checked."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _codec.body(rest, _read)
