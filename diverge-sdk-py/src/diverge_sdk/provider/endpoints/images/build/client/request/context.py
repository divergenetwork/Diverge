"""The directory a build reads from."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

from .... import _codec

__all__ = ["Context", "write_context", "read_context"]


class Context(Model):
    """A directory of one of the caller's volumes, as the context and the
    working directory of a build: the same two members a `VolumeMount`
    names its host side by, and nothing else.

    The build reads it (the Containerfile's `COPY` and `ADD` resolve
    against it) and writes nothing into it, so there is no mode: a build
    takes the volume's shared hold for its life, as a mount does. The
    path is components into the volume, so a caller cannot escape
    upward: `..` is a name, not an instruction."""

    volume_name: str
    """Which volume, by the name a listing gave it."""
    volume_relative_path: list[str]
    """How far into that volume the context is, as path components
    relative to it. Empty is the volume itself."""


def write_context(writer: postcard.Writer, context: Context) -> None:
    """As postcard."""
    writer.string(context.volume_name)
    _codec.write_strings(writer, context.volume_relative_path)


def read_context(reader: postcard.Reader) -> Context:
    """Read from postcard."""
    volume_name = reader.string()
    return Context(volume_name=volume_name, volume_relative_path=_codec.read_strings(reader))
