"""What a scope's answer came to, as far as whether it was allowed."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, TypeAlias

__all__ = ["Verdict", "Response", "Hook"]


@dataclass(frozen=True, slots=True)
class Response:
    """The first response frame's payload, as it goes out, for the hook
    to read."""

    payload: bytes


Verdict: TypeAlias = Literal["allowed", "nothing"] | Response
"""The first word on whether a scope was served, told once to whoever
set a `Hook` on its `ScopeHandle`. The rules:

1. `"allowed"`: the server said so itself, with `ScopeHandle.allowed`,
   the moment whatever judges the request let it through, for a scope
   whose first answer is long in coming.
2. `Response`: the first response frame's payload, as it goes out.
3. `"nothing"`: the scope finished, or was let go, with no response
   before it.

Whichever comes first is told, and nothing after it."""

Hook: TypeAlias = Callable[[Verdict], None]
"""What is told the `Verdict`: called once."""
