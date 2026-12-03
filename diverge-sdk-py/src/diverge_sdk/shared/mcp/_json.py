"""MCP's shapes as the Rust writes them: rmcp's JSON.

Private to `shared.mcp`. An `mcp_types` model is written member by
member in its declaration order, under its wire name, with what rmcp
would leave out left out: a member that is `None` (rmcp skips its
`None`s), and a member that was never set and only holds the model's
default (rmcp writes an `Option` only when it is `Some`, so a result
read without `isError` is written without it). A discriminator (a
`Literal` member such as a content block's `type` or a notification's
`method`) is always written, set or not. A member typed `Any` that was
set to `None` is a JSON `null` and is kept, as rmcp keeps a present
`"structuredContent": null`. Inside an open map (`_meta`, `arguments`)
every value is kept as it is, `null` included. Floats are written as
serde_json writes them.
"""

from __future__ import annotations

import json as _json
import math
from decimal import Decimal
from typing import Any, Literal, get_args, get_origin

from pydantic import BaseModel
from pydantic_core import to_jsonable_python

__all__ = ["plain", "dump"]


def _discriminator(annotation: Any) -> bool:
    """Whether a member's type is one literal value: a discriminator."""
    return get_origin(annotation) is Literal and len(get_args(annotation)) == 1


def _keep(value: Any, dumped: Any) -> Any:
    """`dumped` (pydantic's own JSON-mode dump of `value`, every member
    under its wire name) with what rmcp would leave out taken out,
    walking `value` beside it to know what was set."""
    if isinstance(value, BaseModel) and isinstance(dumped, dict):
        whole: dict[str, Any] = dumped  # type: ignore[assignment]
        out: dict[str, Any] = {}
        for name, field in type(value).model_fields.items():
            if name not in value.model_fields_set and not _discriminator(field.annotation):
                continue
            item = getattr(value, name)
            if item is None and field.annotation is not Any:
                continue
            wire = field.serialization_alias or field.alias or name
            out[wire] = _keep(item, whole.get(wire))
        extra = value.__pydantic_extra__
        if extra:
            for key in extra:
                out[key] = whole.get(key)
        return out
    if isinstance(value, (list, tuple)) and isinstance(dumped, list):
        items: list[Any] = list(value)  # type: ignore[arg-type]
        return [_keep(item, part) for item, part in zip(items, dumped)]  # type: ignore[arg-type]
    return dumped


def plain(value: Any) -> Any:
    """`value` as the plain JSON value rmcp would write for it."""
    if isinstance(value, BaseModel):
        return _keep(value, value.model_dump(mode="json", by_alias=True, round_trip=True))
    return to_jsonable_python(value)


def _float(value: float) -> str:
    """A float as serde_json writes it (the `ryu` crate's layout), and
    `null` for one that is not finite."""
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
        return out + digits + "0" * k + ".0"
    if 0 < kk <= 16:
        return out + digits[:kk] + "." + digits[kk:]
    if -5 < kk <= 0:
        return out + "0." + "0" * (-kk) + digits
    if length == 1:
        return out + f"{digits}e{kk - 1}"
    return out + f"{digits[0]}.{digits[1:]}e{kk - 1}"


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
    elif isinstance(value, list):
        out.append("[")
        for index, item in enumerate(value):  # type: ignore[arg-type]
            if index:
                out.append(",")
            _write(item, out)
        out.append("]")
    else:
        raise TypeError(f"not a JSON value: {type(value).__name__}")


def dump(value: Any) -> bytes:
    """`value` (an `mcp_types` model, or anything `plain` takes) as
    compact JSON in UTF-8, as rmcp writes it."""
    out: list[str] = []
    _write(plain(value), out)
    return "".join(out).encode("utf-8")
