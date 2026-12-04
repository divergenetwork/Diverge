"""MCP's shapes as the Rust writes them: rmcp's JSON.

Private to `shared.mcp`. An `mcp_types` model is written member by
member in rmcp's declaration order (`_ORDER`; a model it does not name
in its own declaration order, every member kept), under its wire name.
A model `_ORDER` names is written with rmcp's members alone: a member
rmcp's struct does not have (a tool's `execution`, a call's `task`, an
extra member a model allows) is dropped, as the Rust drops it reading
the value into rmcp's struct. What rmcp would leave out is left out: a member that is `None` (rmcp skips its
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

from mcp_types import (
    Annotations,
    AudioContent,
    BlobResourceContents,
    CallToolRequestParams,
    CallToolResult,
    CancelledNotificationParams,
    EmbeddedResource,
    ErrorData,
    Icon,
    ImageContent,
    ListResourcesResult,
    ListToolsResult,
    LoggingMessageNotificationParams,
    PaginatedRequestParams,
    ProgressNotificationParams,
    ReadResourceRequestParams,
    ReadResourceResult,
    Resource,
    ResourceLink,
    ResourceUpdatedNotificationParams,
    TextContent,
    TextResourceContents,
    Tool,
    ToolAnnotations,
)
from pydantic import BaseModel
from pydantic.fields import FieldInfo
from pydantic_core import to_jsonable_python

from diverge_sdk.wire.encode import write_value as _write

__all__ = ["plain", "dump"]


_ORDER: dict[type[BaseModel], tuple[str, ...]] = {
    # rmcp's `model.rs` and `model/*.rs`, each struct's members by wire
    # name in its declaration order; a content block's `type` first, as
    # its internally tagged `ContentBlock` writes it, and a resource
    # link's `Resource` members flat behind it.
    CallToolResult: ("resultType", "content", "structuredContent", "isError", "_meta"),
    ListToolsResult: ("resultType", "_meta", "nextCursor", "ttlMs", "cacheScope", "tools"),
    ListResourcesResult: ("resultType", "_meta", "nextCursor", "ttlMs", "cacheScope", "resources"),
    ReadResourceResult: ("resultType", "ttlMs", "cacheScope", "contents", "_meta"),
    Tool: ("name", "title", "description", "inputSchema", "outputSchema", "annotations", "icons", "_meta"),
    ToolAnnotations: ("title", "readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"),
    Resource: ("uri", "name", "title", "description", "mimeType", "size", "icons", "_meta", "annotations"),
    ResourceLink: ("type", "uri", "name", "title", "description", "mimeType", "size", "icons", "_meta", "annotations"),
    TextContent: ("type", "text", "_meta", "annotations"),
    ImageContent: ("type", "data", "mimeType", "_meta", "annotations"),
    AudioContent: ("type", "data", "mimeType", "_meta", "annotations"),
    EmbeddedResource: ("type", "resource", "_meta", "annotations"),
    TextResourceContents: ("uri", "mimeType", "text", "_meta"),
    BlobResourceContents: ("uri", "mimeType", "blob", "_meta"),
    Annotations: ("audience", "priority", "lastModified"),
    Icon: ("src", "mimeType", "sizes", "theme"),
    ErrorData: ("code", "message", "data"),
    CallToolRequestParams: ("_meta", "name", "arguments", "inputResponses", "requestState"),
    ReadResourceRequestParams: ("_meta", "uri", "inputResponses", "requestState"),
    PaginatedRequestParams: ("_meta", "cursor"),
    # A notification's params: rmcp writes `_meta` first, then the rest.
    CancelledNotificationParams: ("_meta", "requestId", "reason"),
    ProgressNotificationParams: ("_meta", "progressToken", "progress", "total", "message"),
    LoggingMessageNotificationParams: ("_meta", "level", "logger", "data"),
    ResourceUpdatedNotificationParams: ("_meta", "uri"),
}
"""rmcp's member order for each `mcp_types` model whose own differs, or
may: the order the Rust writes the same value in."""


def _wire(name: str, field: FieldInfo) -> str:
    """A member's name on the wire."""
    return field.serialization_alias or field.alias or name


def _order(model: type[BaseModel]) -> tuple[str, ...] | None:
    """rmcp's members for `model`, in order: `_ORDER`'s for the nearest
    class of its MRO the table names; `None` for a model it does not."""
    return next((_ORDER[base] for base in model.__mro__ if base in _ORDER), None)


def _fields(model: type[BaseModel]) -> list[tuple[str, FieldInfo]]:
    """`model`'s members in the order rmcp writes them: for a model
    `_ORDER` names, rmcp's members alone in its order, a member rmcp
    does not have dropped; for any other, all of them in its own."""
    fields = list(model.model_fields.items())
    order = _order(model)
    if order is None:
        return fields
    rank = {wire: index for index, wire in enumerate(order)}
    return sorted(
        (item for item in fields if _wire(*item) in rank),
        key=lambda item: rank[_wire(*item)],
    )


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
        for name, field in _fields(type(value)):
            if name not in value.model_fields_set and not _discriminator(field.annotation):
                continue
            item = getattr(value, name)
            if item is None and field.annotation is not Any:
                continue
            wire = _wire(name, field)
            out[wire] = _keep(item, whole.get(wire))
        extra = value.__pydantic_extra__
        if extra and _order(type(value)) is None:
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
