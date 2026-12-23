"""Performing a tools connect: `execute` opens the scope and reads the
one answer; what it hands back is an `ExecuteHandle`, the scope held,
with every channel a client may open on it as a method. It answers what
the civilization asks on the connect as a caller that serves no message does.
`execute_attended` hands those asks back instead, as `Asks`: what a
civilization that holds the connect for an agent serves."""

from .asks import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403
from .hold import *  # noqa: F403

__all__ = [
    "execute",
    "execute_attended",
    "ExecuteError",
    "ExecuteErrorKind",
    "ExecuteHandle",
    "End",
    "McpNotificationsStream",
    "Ask",
    "AskMessage",
    "AskMessageCancel",
    "Asks",
    "Answers",
    "Hold",
    "HoldError",
    "HoldErrorKind",
]
