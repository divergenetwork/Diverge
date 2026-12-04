"""What a manager says a deletion did."""

from __future__ import annotations

from typing import Literal

__all__ = ["Deletion"]

Deletion = Literal["deleted", "in_use", "platform_not_held"]
"""The image is gone, or the platforms named of it are; a running
container runs it and it stays; or a platform named is not held. The
three things a provider can answer without failing. A failure is the
manager's own error, outside this, and `in_use` is deliberately not one,
because a caller has to be able to tell "stop the container and ask
again" from "something went wrong". Never on the wire: what a provider's
manager hands its handler."""
