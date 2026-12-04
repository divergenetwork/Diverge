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

from typing import Any, Literal, cast, get_args, get_origin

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
    Notification,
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


_TYPED: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "notifications/cancelled": (("requestId", "reason"), ()),
    "notifications/progress": (("progressToken", "progress", "total", "message"), ("progressToken", "progress")),
    "notifications/message": (("level", "logger", "data"), ("level", "data")),
    "notifications/resources/updated": (("uri",), ("uri",)),
    "notifications/subscriptions/acknowledged": (("notifications",), ("notifications",)),
}
"""The typed variants of rmcp's `ServerNotification`, by method: each
params struct's members after `_meta`, in declaration order, and those
of them it requires (the rest are `Option`s, skipped when `None`).
`notifications/tasks` is `_task_params`'s."""

_NO_PARAM = frozenset(
    {
        "notifications/resources/list_changed",
        "notifications/tools/list_changed",
        "notifications/prompts/list_changed",
    }
)
"""The variants of rmcp's `ServerNotification` that are
`NotificationNoParam`."""

_TASK = ("taskId", "status", "statusMessage", "createdAt", "lastUpdatedAt", "ttlMs", "pollIntervalMs")
"""A `Task`'s members; `ttlMs` is an `Option` serde writes `null`."""

_TASK_PAYLOAD = {"input_required": "inputRequests", "completed": "result", "failed": "error"}
"""The payload member a task's `status` requires; a status not here has
none."""

_TASK_STATUSES = frozenset({"working", "input_required", "completed", "failed", "cancelled"})
"""A `TaskStatus`, as rmcp reads one."""


def _task_params(params: dict[str, Any]) -> dict[str, Any] | None:
    """A `TaskStatusNotificationParams`'s members after `_meta`, or `None`
    where rmcp would not read them as one: the `Task`'s members (`ttlMs`
    written `null` where absent), then the one payload member its status
    requires, and no other."""
    status = params.get("status")
    if (
        not isinstance(params.get("taskId"), str)
        or not isinstance(status, str)
        or status not in _TASK_STATUSES
        or not isinstance(params.get("createdAt"), str)
        or not isinstance(params.get("lastUpdatedAt"), str)
    ):
        return None
    payload = _TASK_PAYLOAD.get(status)
    if payload is not None and not isinstance(params.get(payload), dict):
        return None
    out: dict[str, Any] = {}
    for key in _TASK:
        item = params.get(key)
        if key == "ttlMs":
            out[key] = item
        elif item is not None:
            out[key] = item
    if payload is not None:
        out[payload] = params[payload]
    return out


_SUBSCRIPTION_FILTER = ("toolsListChanged", "promptsListChanged", "resourcesListChanged", "resourceSubscriptions")
"""A `SubscriptionFilter`'s members, every one an `Option` skipped when
`None`."""


def _subscription_filter(value: Any) -> Any:
    """A `SubscriptionFilter`, or `None` where it is not an object."""
    if not isinstance(value, dict):
        return None
    filter_ = cast(dict[str, Any], value)
    return {key: filter_[key] for key in _SUBSCRIPTION_FILTER if filter_.get(key) is not None}


_WRITERS: dict[str, Any] = {"notifications": _subscription_filter}
"""The writers of typed params members that are rmcp structs themselves;
`None` from one is a value rmcp cannot read."""


def _typed_params(members: tuple[str, ...], required: tuple[str, ...], params: dict[str, Any]) -> dict[str, Any] | None:
    """A typed notification's params members after `_meta`, or `None`
    where rmcp would not read them as its struct: a required member
    absent or `null` (`data`, a `Value`, may be `null`)."""
    params = dict(params)
    for key, write in _WRITERS.items():
        if key in members and params.get(key) is not None:
            written = write(params[key])
            if written is None:
                return None
            params[key] = written
    out: dict[str, Any] = {}
    for key in members:
        if key in required:
            if key not in params or (params[key] is None and key != "data"):
                return None
            out[key] = params[key]
        elif params.get(key) is not None:
            out[key] = params[key]
    return out


def _notification(value: dict[str, Any]) -> dict[str, Any]:
    """A `ServerNotification`, written as rmcp 3.11.0's `serde_impl.rs`
    writes it. rmcp reads the union untagged, each variant fixed to its
    method, a `CustomNotification` last; what it writes is the variant's:

    1. `_meta` is taken out of `params` on read and written back as the
       params' FIRST member, wherever it was; a `_meta` of `null` is none.
    2. A `NotificationNoParam` (the three `list_changed`) is `{"method"}`
       alone, or `{"method","params":{"_meta"}}` where there is a
       `_meta`: any other params member is dropped, and an empty
       `params` is not written.
    3. A typed `Notification<M, P>` ALWAYS writes `params`: absent or
       `null` reads as `{}`, so a notification with nothing in it is
       `"params":{}`. After `_meta`, the params struct's members in its
       order, an optional one skipped when absent or `null`, any other
       dropped.
    4. A typed one rmcp cannot read as its struct (a required member
       missing) is read as the custom notification instead, rule 5.
    5. A `CustomNotification` (any other method, MCP's
       `notifications/elicitation/complete` among them) ALWAYS writes
       `params`: `null` where there are none, else `_meta` first and the
       rest as they came."""
    method = value.get("method")
    if not isinstance(method, str):
        return value
    raw = value.get("params")
    params: dict[str, Any] | None = cast(dict[str, Any], raw) if isinstance(raw, dict) else None
    meta = None if params is None else params.get("_meta")
    head: dict[str, Any] = {} if meta is None else {"_meta": meta}
    if method in _NO_PARAM:
        return {"method": method} if meta is None else {"method": method, "params": head}
    rest: dict[str, Any] | None
    if method in _TYPED:
        rest = _typed_params(*_TYPED[method], params or {})
    elif method == "notifications/tasks":
        rest = _task_params(params or {})
    else:
        rest = None
    if rest is not None:
        return {"method": method, "params": {**head, **rest}}
    if params is None:
        return {"method": method, "params": None}
    return {"method": method, "params": {**head, **{key: item for key, item in params.items() if key != "_meta"}}}


def plain(value: Any) -> Any:
    """`value` as the plain JSON value rmcp would write for it: a
    notification as `_notification` writes it."""
    if isinstance(value, Notification):
        return _notification(_keep(value, value.model_dump(mode="json", by_alias=True, round_trip=True)))
    if isinstance(value, BaseModel):
        return _keep(value, value.model_dump(mode="json", by_alias=True, round_trip=True))
    return to_jsonable_python(value)


def dump(value: Any) -> bytes:
    """`value` (an `mcp_types` model, or anything `plain` takes) as
    compact JSON in UTF-8, as rmcp writes it."""
    out: list[str] = []
    _write(plain(value), out)
    return "".join(out).encode("utf-8")
