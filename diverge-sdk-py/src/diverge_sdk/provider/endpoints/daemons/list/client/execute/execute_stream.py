"""The listing, as it is sent."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.provider.endpoints import _execute

from ...server import response

__all__ = ["ExecuteStream", "ExecuteStreamError", "terminal"]

ExecuteStream: TypeAlias = _execute.ExecuteStream[response.Frame]
"""The listing, one `response.Frame` per item, in the order the provider
sends them: every announced identity as added, the word that the listing
is whole, and from then on identities added and removed, and listening
changes, as they happen. Ends at the provider's finish (after the
cancel, or the connection ending). `already_open` and `unsupported` end
it as its `ExecuteStreamError`."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the provider's finish: `closed`,
`frame`, `misrouted`, `response`; or the two refusals, `already_open`
(this connection has a daemons list open already) and `unsupported` (the
provider lists no identities)."""


def terminal(frame: response.Frame) -> _execute.Terminated | None:
    """Which answers end the listing: the two refusals."""
    if frame == "already_open":
        return _execute.Terminated("already_open")
    if frame == "unsupported":
        return _execute.Terminated("unsupported")
    return None
