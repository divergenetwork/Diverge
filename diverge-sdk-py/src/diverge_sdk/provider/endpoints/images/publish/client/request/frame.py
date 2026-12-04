"""What a client's request frame carries for an image publish."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.containers.request.reference import Reference
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from .... import _codec
from .credential import Credential, read_credential, write_credential

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Publish an image the caller holds to a registry.

    1. **The image is the caller's.** Any other digest is `not_found`.
    2. **Whole, or not at all.** A publish sends every platform the
       image's manifest names; an image that holds only some is
       `incomplete`.
    3. **A registry the provider lists.** Any other is
       `registry_unlisted`.
    4. **As it is held.** Byte for byte, so the registry holds it by the
       digest the Store does.
    5. **The tags, or none.** With none, the image is published by its
       digest alone: `<registry>/<name>@<digest>`.
    6. **Recorded.** `published` adds the reference to the image's
       `references`, unless it is there already.

    Postcard after the tag, as the rest of the Store's requests are."""

    digest: str
    """Which image, by its manifest digest, `<algorithm>:<hex>`."""
    reference: Reference
    """Where it goes: the registry, and the repository path there."""
    tags: list[str]
    """The tags to put on it there, each one to 128 of letters, digits,
    `_`, `.` and `-`, the first not `.` or `-`. Empty, by digest
    alone."""
    credential: Credential | None
    """What to write as; `None` asks the registry as nobody. One postcard
    byte, `0` for none and `1` followed by the credential."""


TAG = 19
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def _write(writer: postcard.Writer, frame: Frame) -> None:
    writer.string(frame.digest)
    _codec.write_reference(writer, frame.reference)
    _codec.write_strings(writer, frame.tags)
    writer.option(frame.credential, write_credential)


def _read(reader: postcard.Reader) -> Frame:
    digest = reader.string()
    reference = _codec.read_reference(reader)
    tags = _codec.read_strings(reader)
    return Frame(digest=digest, reference=reference, tags=tags, credential=reader.option(read_credential))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _codec.payload(TAG, frame, _write)


def decode(data: bytes) -> Frame:
    """The tag checked, then the postcard read."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _codec.body(rest, _read)
