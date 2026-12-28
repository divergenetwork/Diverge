"""Logs: what the civilization keeps of an agent, a tool or an account.

Each has a log of its own, and a log is its owner's alone: an agent's
is `agent_log`,
what its run streamed; a tool's is `tool_log`, every
call and read routed into it; an account's is `command_log`,
every request it put to the civilization. Two logs may each tell of
one exchange, a message sent and a message received, and neither
refers to the other. A log is deleted with its owner.

Whose log a request is of is its `Subject`. `list` is the one request:
it reads a log, narrowed, and perhaps watches it, and each item it
sends is an `Entry`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .entry import *  # noqa: F403
from .subject import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        list as list,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("list",))
