"""How a payload's bytes come back out as a type.

Deliberately narrower than "parse": a decoder says which format a
payload is in, and says it once, beside the type, so a payload has
exactly one wire form. The bytes handed to a decoder are the payload
alone; the frame header has already been split off.
"""

from __future__ import annotations

import inspect
import json as _json
from collections.abc import Callable
from typing import Any, Literal, TypeAlias, TypeVar

from pydantic import BaseModel, TypeAdapter, ValidationError

__all__ = ["Decode", "DecodeError", "DecodeErrorKind", "split_tag", "text", "json_of", "parse"]

DecodeErrorKind = Literal["empty", "unexpected_tag", "body"]
"""Why a tagged payload could not be read."""

T = TypeVar("T")

Decode: TypeAlias = Callable[[bytes], T]
"""A decoder: the payload bytes to the value they carry, raising
`DecodeError` (or the payload's own error) for bytes that are not
it. The Rust's `Decode` trait, as the function beside each type that
implements it."""


class DecodeError(Exception):
    """A payload with no tag byte at all, a tag that names no variant
    of the type being read, or a body that would not parse as what the
    tag promised. The one decode failure every frame raises: the
    parser's own error is its `__cause__`."""

    kind: DecodeErrorKind
    """Which."""
    tag: int | None
    """The tag read, for `unexpected_tag`."""

    def __init__(self, kind: DecodeErrorKind, tag: int | None = None) -> None:
        super().__init__(
            "the payload is empty"
            if kind == "empty"
            else f"the tag {tag} names no variant"
            if kind == "unexpected_tag"
            else "the body would not parse"
        )
        self.kind = kind
        self.tag = tag


def split_tag(data: bytes) -> tuple[int, bytes]:
    """The tag byte and the rest; an empty payload is the `empty` error."""
    if not data:
        raise DecodeError("empty")
    return data[0], data[1:]


def text(data: bytes) -> str:
    """`data` as UTF-8 text; bytes that are not are the `body` error."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as cause:
        raise DecodeError("body") from cause


def json_of(data: bytes) -> Any:
    """`data` as one JSON value; anything else is the `body` error."""
    try:
        return _json.loads(text(data))
    except ValueError as cause:
        raise DecodeError("body") from cause


def parse(kind: type[T] | TypeAdapter[T], data: bytes) -> T:
    """`data` as one JSON value of `kind`, a model or an adapter,
    validated; anything else is the `body` error, with pydantic's own
    error, which names the member that failed, as its cause."""
    try:
        if isinstance(kind, TypeAdapter):
            return kind.validate_json(data)
        if inspect.isclass(kind) and issubclass(kind, BaseModel):
            return kind.model_validate_json(data)  # type: ignore[return-value]
        return TypeAdapter(kind).validate_json(data)
    except (ValidationError, ValueError) as cause:
        raise DecodeError("body") from cause
