"""A value's canonical bytes: what is hashed."""

from __future__ import annotations

import builtins
import hashlib
import json as _json
import math
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, TypeAdapter

from .sort import sort_object_keys

__all__ = ["bytes", "sha256"]

def _float(value: float) -> str:
    """A float as serde_json writes it: the shortest digits that read
    back as the same float, laid out as the `ryu` crate lays them out
    (`1e16`, `0.00001`, `1.0`), and `null` for one that is not
    finite."""
    if not math.isfinite(value):
        return "null"
    if value == 0:
        return "-0.0" if math.copysign(1.0, value) < 0 else "0.0"
    sign, digit_tuple, exponent = Decimal(repr(value)).as_tuple()
    written = "".join(str(digit) for digit in digit_tuple).lstrip("0")
    digits = written.rstrip("0")
    k = int(exponent) + len(written) - len(digits)
    length = len(digits)
    kk = length + k
    out = "-" if sign else ""
    if 0 <= k and kk <= 16:
        out += digits + "0" * k + ".0"
    elif 0 < kk <= 16:
        out += digits[:kk] + "." + digits[kk:]
    elif -5 < kk <= 0:
        out += "0." + "0" * (-kk) + digits
    elif length == 1:
        out += f"{digits}e{kk - 1}"
    else:
        out += f"{digits[0]}.{digits[1:]}e{kk - 1}"
    return out


def _write(value: Any, out: list[str]) -> None:
    if value is None:
        out.append("null")
    elif value is True:
        out.append("true")
    elif value is False:
        out.append("false")
    elif isinstance(value, int):
        out.append(str(value))
    elif isinstance(value, float):
        out.append(_float(value))
    elif isinstance(value, str):
        out.append(_json.dumps(value, ensure_ascii=False))
    elif isinstance(value, dict):
        out.append("{")
        for index, (key, item) in enumerate(value.items()):  # type: ignore[union-attr]
            if index:
                out.append(",")
            out.append(_json.dumps(key, ensure_ascii=False))
            out.append(":")
            _write(item, out)
        out.append("}")
    elif isinstance(value, (list, tuple)):
        out.append("[")
        for index, item in enumerate(value):  # type: ignore[arg-type]
            if index:
                out.append(",")
            _write(item, out)
        out.append("]")
    else:
        raise TypeError(f"not a JSON value: {type(value).__name__}")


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
