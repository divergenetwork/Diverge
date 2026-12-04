"""What a read scope could not do before it was answered held."""

from __future__ import annotations

from typing import Literal

from ..... import _one_shot

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal[
    "send", "request", "closed", "frame", "unanswered", "misrouted", "response", "not_found", "unsupported", "provider"
]
"""Why a read scope was not held: the request not going out or not
encoding; the connection ending first; a frame that would not read; the
scope finishing with no answer; a frame routed here by mistake; an
answer that did not parse; or the provider's own answer that is not
`held`: `not_found`, `unsupported`, or its error, `provider`, carried as
`refusal`. The last three are what the provider said; the rest, the
absence of an answer."""

ExecuteError = _one_shot.ExecuteError
"""A read scope that did not come to be held: see `ExecuteErrorKind`."""
