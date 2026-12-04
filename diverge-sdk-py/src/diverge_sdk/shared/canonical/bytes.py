"""A value's canonical bytes: what is hashed."""

from __future__ import annotations

import builtins
import hashlib
from typing import Any

from pydantic import BaseModel, TypeAdapter

from diverge_sdk.wire.encode import write_value as _write

from .sort import sort_object_keys

__all__ = ["bytes", "sha256"]

def bytes(value: Any, adapter: TypeAdapter[Any] | None = None) -> builtins.bytes:
    """The value as compact JSON with every object key sorted at every
    depth: the bytes every id that is a hash is the SHA-256 of. A
    model is taken in its JSON form (wire names, skipped members left
    out); a union is taken by the `adapter` that states it; anything
    else is a JSON value as it is. Floats are written as serde_json
    writes them."""
    if adapter is not None:
        plain = adapter.dump_python(value, mode="json", by_alias=True)
    elif isinstance(value, BaseModel):
        plain = value.model_dump(mode="json", by_alias=True)
    else:
        plain = value
    out: list[str] = []
    _write(sort_object_keys(plain), out)
    return "".join(out).encode("utf-8")


def sha256(value: Any, adapter: TypeAdapter[Any] | None = None) -> str:
    """The lowercase hexadecimal SHA-256 of `value`'s canonical bytes."""
    return hashlib.sha256(bytes(value, adapter)).hexdigest()
