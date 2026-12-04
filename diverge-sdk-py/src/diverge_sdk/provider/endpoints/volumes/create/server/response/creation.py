"""What a provider's volume manager answers for a create."""

from __future__ import annotations

from typing import Literal

__all__ = ["Creation"]

Creation = Literal["created", "insufficient_capacity"]
"""The volume exists, or the provider had no room for it: the two things
a provider can answer without failing. A failure is the manager's own
error, outside this, and `insufficient_capacity` is deliberately not
one, because a caller has to be able to tell "there is no room for
that" from "something went wrong". `created`: the volume exists, at the
size asked for. `insufficient_capacity`: the provider cannot reserve
that many bytes, and nothing exists."""
