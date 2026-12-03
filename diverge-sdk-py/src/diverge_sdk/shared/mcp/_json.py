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

from typing import Any, Literal, get_args, get_origin

from pydantic import BaseModel
from pydantic_core import to_jsonable_python

from diverge_sdk.wire.encode import write_value as _write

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


def dump(value: Any) -> bytes:
    """`value` (an `mcp_types` model, or anything `plain` takes) as
    compact JSON in UTF-8, as rmcp writes it."""
    out: list[str] = []
    _write(plain(value), out)
    return "".join(out).encode("utf-8")
