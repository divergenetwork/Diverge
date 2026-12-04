"""An announce, held."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.provider.endpoints import _execute

from ...server import response

__all__ = ["ExecuteStream", "ExecuteStreamError", "terminal"]

ExecuteStream: TypeAlias = _execute.ExecuteStream[response.Frame]
"""An announce's scope, read: it yields nothing while the announce
stands, and ends at the finish (after the cancel, or with the
connection) or with a refusal as its error. Every response an announce
has is a refusal, so the stream has no items; reading it is waiting for
the announce to end."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the announce ended short of the provider's finish: `closed`,
`frame`, `misrouted`, `response`; or the two refusals, `already_open`
and `unsupported`."""


def terminal(frame: response.Frame) -> _execute.Terminated | None:
    """Every answer ends the announce: each is a refusal."""
    return _execute.Terminated(frame)
