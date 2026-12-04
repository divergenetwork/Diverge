"""The one failure."""

from __future__ import annotations

from pydantic import JsonValue, TypeAdapter

__all__ = ["Error", "ERROR", "JsonValue", "encode", "decode"]

Error = JsonValue
"""A failure, as every endpoint answers one: a JSON value and nothing
more. It says so little on purpose: a failure that means different
things in different modules is a failure every consumer has to learn
twice, so the value is the server's to shape and the client's to show.
It is JSON even inside a postcard payload, since an arbitrary value has
no form in a format with no self-description."""

ERROR: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)


def encode(error: Error) -> bytes:
    """The error as compact JSON."""
    from diverge_sdk.wire.encode import json

    return json(error, ERROR)


def decode(data: bytes) -> Error:
    """The error out of its JSON."""
    from diverge_sdk.wire.decode import parse

    return parse(ERROR, data)
