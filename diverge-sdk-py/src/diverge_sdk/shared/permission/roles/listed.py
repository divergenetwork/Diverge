"""The roles a grant lists."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["Listed"]


class Listed(Strict):
    """Exactly the roles listed, as a grant's `within` names them: the
    object `{"names":[...]}`, one member and no other, so that it
    decodes as neither the word `"any"` nor a tags test. Each is a role
    by its name. It reaches those and no other, whatever their tags; one
    that does not exist, or no longer does, is reached by nothing. An
    empty list reaches nothing."""

    names: list[str]
    """The roles reached."""
