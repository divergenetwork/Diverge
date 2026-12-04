"""What can go wrong between a FUSE ask and its answer.

A decode failure is the shared `DecodeError`, as everywhere: these are
its FUSE forms, each with the Rust variant as its `reason`. An encode
failure is a length that does not fit its two-byte prefix.
"""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.decode import DecodeError

__all__ = [
    "RequestError",
    "RequestErrorKind",
    "RequestEncodeError",
    "RequestEncodeErrorKind",
    "ResponseError",
    "ResponseErrorKind",
    "ResponseEncodeError",
    "ResponseEncodeErrorKind",
]

RequestErrorKind = Literal["truncated", "id_utf8", "path_utf8"]
"""Why an ask did not decode."""


class RequestError(DecodeError):
    """An ask that did not decode: shorter than its prefixes promise
    (`truncated`), or an id (`id_utf8`) or a path (`path_utf8`) that is
    not UTF-8. A `DecodeError` of kind `body`."""

    reason: RequestErrorKind
    """Which."""

    def __init__(self, reason: RequestErrorKind) -> None:
        super().__init__("body")
        self.args = (
            "fuse request is shorter than it promises"
            if reason == "truncated"
            else "fuse mount id is not utf-8"
            if reason == "id_utf8"
            else "fuse path is not utf-8",
        )
        self.reason = reason


RequestEncodeErrorKind = Literal["id_length", "path_length"]
"""Which field did not fit."""


class RequestEncodeError(ValueError):
    """An ask that cannot be written: an id (`id_length`) or a path
    (`path_length`) longer than its two-byte length prefix can say."""

    kind: RequestEncodeErrorKind
    """Which."""
    length: int
    """How many bytes it is."""

    def __init__(self, kind: RequestEncodeErrorKind, length: int) -> None:
        super().__init__(f"fuse {'mount id' if kind == 'id_length' else 'path'} is {length} bytes, more than 65535")
        self.kind = kind
        self.length = length


ResponseErrorKind = Literal["empty", "unknown_kind", "message_utf8", "truncated", "name_utf8"]
"""Why an answer did not decode."""


class ResponseError(DecodeError):
    """An answer that did not decode: no kind byte (`empty`, a
    `DecodeError` of kind `empty`), a kind byte no answer is
    (`unknown_kind`, of kind `unexpected_tag`), or an error message
    (`message_utf8`), a body shorter than it promises (`truncated`) or
    an entry name (`name_utf8`) that is not what it says (of kind
    `body`)."""

    reason: ResponseErrorKind
    """Which."""

    def __init__(self, reason: ResponseErrorKind, tag: int | None = None) -> None:
        super().__init__("empty" if reason == "empty" else "unexpected_tag" if reason == "unknown_kind" else "body", tag)
        self.args = (
            "fuse response is empty"
            if reason == "empty"
            else f"unknown fuse response kind {tag}"
            if reason == "unknown_kind"
            else "fuse error message is not utf-8"
            if reason == "message_utf8"
            else "fuse answer is shorter than it promises"
            if reason == "truncated"
            else "fuse entry name is not utf-8",
        )
        self.reason = reason


ResponseEncodeErrorKind = Literal["name_length"]
"""Which field did not fit."""


class ResponseEncodeError(ValueError):
    """An answer that cannot be written: an entry name longer than its
    two-byte length prefix can say."""

    kind: ResponseEncodeErrorKind
    """Which."""
    length: int
    """How many bytes it is."""

    def __init__(self, kind: ResponseEncodeErrorKind, length: int) -> None:
        super().__init__(f"fuse entry name is {length} bytes, more than 65535")
        self.kind = kind
        self.length = length
