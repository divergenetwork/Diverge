"""What a provider's volume manager answers for an edit."""

from __future__ import annotations

from typing import Literal

__all__ = ["Edit"]

Edit = Literal["edited", "insufficient_capacity", "content_too_large"]
"""The volume has the change asked for, or one of two reasons it does
not: the three things a provider can answer without failing. A failure
is the manager's own error, outside this, and the two refusals are
deliberately not one, because a caller has to be able to tell "there is
no room for that" and "that is smaller than what is in it" from
"something went wrong". `edited`: the volume has the change.
`insufficient_capacity`: the provider cannot reserve that many bytes,
and the size is as it was. `content_too_large`: the volume holds more
than the size asked for, so it cannot be shrunk to it."""
