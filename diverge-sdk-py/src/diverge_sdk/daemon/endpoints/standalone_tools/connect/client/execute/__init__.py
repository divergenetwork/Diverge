"""Performing a standalone tools connect: `execute` opens the scope and reads the
one answer; what it hands back is an `ExecuteHandle`, the scope held,
with every channel a client may open on it as a method."""

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403

__all__ = ["execute", "ExecuteError", "ExecuteErrorKind", "ExecuteHandle", "End", "McpNotificationsStream"]

__getattr__, __dir__ = submodules(__name__, ())
