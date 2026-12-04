"""A structured decision a caller sent, and who sent it."""

from __future__ import annotations

from typing import Annotated, ClassVar

from pydantic import Field

from diverge_sdk._model import is_none
from diverge_sdk.daemon._flat import Flat
from diverge_sdk.daemon.creator.creator import Creator
from diverge_sdk.provider.endpoints.containers.agents.run.server.response import UserStructuredDecisionsChunk

__all__ = ["UserStructuredDecisions"]


class UserStructuredDecisions(Flat):
    """A structured decision as it landed: the chunk, the id the log
    gave it, and who sent it.

    The id is the log's, a whole number, and is how a
    `StructuredDecisionsResponse` is read against the decision it
    answers. The rules, for one agent's log:

    1. A decision takes one more than the highest id any decision or
       response before it in the log has, and `0` where none has one.
    2. The first response after a decision that no response has yet
       answered takes that decision's id.
    3. Any other response takes one more than the highest id before it,
       and `0` where none has one.

    So `decision, response, response, decision, response` is
    `0, 0, 1, 2, 2`."""

    flattened: ClassVar[str] = "chunk"

    id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The log's id for the decision: see the rules above."""
    sender: Creator | None = Field(default=None, exclude_if=is_none)
    """Who sent it, where the daemon knows: the sender of the message the
    chunk's key names. Absent for a key the daemon did not send."""
    chunk: UserStructuredDecisionsChunk
    """The decision, as the agent's program said it landed."""
