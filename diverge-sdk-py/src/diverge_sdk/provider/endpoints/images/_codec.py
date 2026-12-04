"""The postcard forms of the shared types the Store's frames carry, and
the readings every frame of the family shares.

Not a barrel's: the frames of this family import it by path. The shared
types are JSON where `shared` states them, and the Store's postcard
writes them member by member in declaration order, as serde does: a
`Reference` its registry and its name, a `Source` its variant's index
and its content. Rust's `postcard::from_bytes` reads a value off the
front of its bytes and leaves whatever follows unread, so `body` does
too.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Annotated, TypeVar

from pydantic import AfterValidator, StrictStr

from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.request.reference import Reference
from diverge_sdk.shared.containers.response.source import Registry, RegistrySource, Source
from diverge_sdk.shared.platform import valid
from diverge_sdk.wire import postcard
from diverge_sdk.wire.encode import tagged

from .. import _postcard

__all__: list[str] = []

T = TypeVar("T")


def body(data: bytes, read: Callable[[_postcard.Reader], T]) -> T:
    """A value read off the front of `data`, what follows it left
    unread; bytes that are not the value are the `body` `DecodeError`."""
    return _postcard.decode(data, read)


def payload(tag: int, value: T, write: Callable[[_postcard.Writer, T], object]) -> bytes:
    """The tag, then `value` as postcard."""
    return tagged(tag, _postcard.encode(value, write))


def write_string(writer: postcard.Writer, value: str) -> None:
    """A string: its length, then its UTF-8."""
    writer.string(value)


def read_string(reader: postcard.Reader) -> str:
    """A string, read."""
    return reader.string()


def write_strings(writer: postcard.Writer, strings: Sequence[str]) -> None:
    """A sequence of strings: a count, then each."""
    writer.seq(strings, write_string)


def read_strings(reader: postcard.Reader) -> list[str]:
    """A sequence of strings, read."""
    return reader.seq(read_string)


def write_reference(writer: postcard.Writer, reference: Reference) -> None:
    """A `Reference`: the registry, then the name, each a string."""
    writer.string(reference.registry).string(reference.name)


def read_reference(reader: postcard.Reader) -> Reference:
    """A `Reference`, read."""
    registry = reader.string()
    return Reference(registry=registry, name=reader.string())


_REGISTRY = 0
"""Index of `Source::Registry`."""
_CLIENT = 1
"""Index of `Source::Client`."""
_STORE = 2
"""Index of `Source::Store`."""


def write_source(writer: postcard.Writer, source: Source) -> None:
    """A `Source`: its variant's index, then the registry's reference for
    `registry`."""
    if source == "client":
        writer.varint(_CLIENT)
    elif source == "store":
        writer.varint(_STORE)
    else:
        writer.varint(_REGISTRY).string(source.registry.reference)


def read_source(reader: postcard.Reader) -> Source:
    """A `Source`, read; an index that is none of the three is the
    `varint` postcard error."""
    index = reader.varint()
    if index == _REGISTRY:
        return Registry(registry=RegistrySource(reference=reader.string()))
    if index == _CLIENT:
        return "client"
    if index == _STORE:
        return "store"
    raise postcard.PostcardError("varint")


def error_payload(tag: int, error: shared_error.Error) -> bytes:
    """The tag, then the error's JSON: how every frame of the family
    carries `Error`."""
    return tagged(tag, shared_error.encode(error))


def _distinct(platforms: list[str]) -> list[str]:
    for index, platform in enumerate(platforms):
        if not valid(platform):
            raise ValueError("a platform is `<os>/<architecture>` or `<os>/<architecture>/<variant>`")
        if platform in platforms[:index]:
            raise ValueError("a platform is named once")
    return platforms


Distinct = Annotated[list[StrictStr], AfterValidator(_distinct)]
"""Zero or more platforms, each a platform string and each once: a
string that is none, or one named twice, does not validate."""
