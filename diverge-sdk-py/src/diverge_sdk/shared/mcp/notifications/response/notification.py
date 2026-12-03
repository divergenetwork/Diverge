"""What a server says on its own account."""

from __future__ import annotations

from typing import Annotated, Any

from mcp_types import Notification as McpNotification
from mcp_types import ServerNotification
from pydantic import Field, TypeAdapter

__all__ = ["Notification", "NOTIFICATION", "CustomNotification"]


class CustomNotification(McpNotification[dict[str, Any] | None, str]):
    """A notification of a kind `mcp_types` does not know: any
    `{method, params?}` at all, as rmcp reads a custom notification, so
    that one this package is too old to know arrives as a notification
    rather than as a failure."""

    params: dict[str, Any] | None = None


Notification = Annotated[ServerNotification | CustomNotification, Field(union_mode="left_to_right")]
"""One notification, the whole of MCP's union: narrowing it would mean
deciding on a consumer's behalf what is worth hearing, and would need
revising every time MCP adds one. Each known notification is fixed to
its `method`, which rejects every other value; after them any
`{method, params?}` at all is a `CustomNotification`."""

NOTIFICATION: TypeAdapter[ServerNotification | CustomNotification] = TypeAdapter(Notification)
