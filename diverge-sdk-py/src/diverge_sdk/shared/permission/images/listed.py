"""The providers a grant lists."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.shared.identity import Identity

__all__ = ["Listed"]


class Listed(Strict):
    """Exactly the providers listed, as a grant's `within` names them: the
    object `{"identities":[...]}`, one member and no other, so that it
    decodes as neither the word `"any"` nor a tags test. Each is a
    provider by its identity: the grant acts on the Stores of the
    providers listed. It reaches those and no other, whatever their
    tags; one that does not exist, or no longer does, is reached by
    nothing. An empty list reaches nothing."""

    identities: list[Identity]
    """The providers reached."""
