"""One thing the tool's main stream says: the proxy's word that the
container went active, or inactive."""

from __future__ import annotations

from typing import Literal, TypeAlias

__all__ = ["Event"]

Event: TypeAlias = Literal["active", "inactive"]
"""What a reader of a tool container's main stream gets, one at a time:
the two things it carries after its opening, as the response `Frame`
carries them: the proxy's own `"active"` when an MCP exchange is in
flight where none was (the container is serving until the matching
`"inactive"`), and `"inactive"` when the last in flight has been answered
(the container is idle until the next exchange).

One type for both layers: the provider reads it off the proxy's begin
stream, and the caller reads it off the run's, so a relay between the two
is a match with two arms and no translation."""
