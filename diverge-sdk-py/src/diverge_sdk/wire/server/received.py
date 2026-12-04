"""One thing a client sent that starts something."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, TypeAlias

if TYPE_CHECKING:
    from .scope_handle import ScopeHandle

__all__ = ["Received", "Auth", "Request"]


@dataclass(frozen=True, slots=True)
class Auth:
    """A token, after the handshake: a violation of the rule that each
    end sends exactly one. The session reports it, in the order it came;
    the holder ends the connection."""

    payload: bytes


@dataclass(frozen=True, slots=True)
class Request:
    """A request, beside the scope that answers it. The payload is the
    tag byte and the request's own bytes; it rides beside the handle
    rather than inside it because it is read exactly once, by whatever
    dispatches on it."""

    payload: bytes
    handle: ScopeHandle


Received: TypeAlias = Auth | Request
"""What a `Session` yields: a token, or a request beside the scope that
answers it. Two kinds because a client initiates exactly two things:
everything else a client sends lives inside a scope that already
exists, and the session routes it there without yielding anything."""
