"""The structured decisions response chunk."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.containers.structured_decisions.answer import Answer

from ._mcp import Meta

__all__ = ["StructuredDecisionsResponseChunk", "StructuredDecisionsResponseChunkType"]

StructuredDecisionsResponseChunkType = Literal["structured_decisions_response"]
"""`StructuredDecisionsResponseChunk`'s discriminator."""


class StructuredDecisionsResponseChunk(Model):
    """The agent's answers to a structured decision: one `Answer` for
    each question, keyed by the question's id, each of the kind its
    question is. Whole, never a delta: a decision is answered at once.

    Nothing on the wire ties it to the decision it answers. It answers
    the one whose run it is said in, and the daemon's log numbers the two
    alike."""

    type: StructuredDecisionsResponseChunkType = "structured_decisions_response"
    """The discriminator. See `AgenticLoopChunk`."""
    decisions: dict[str, Answer]
    """Each question's answer, by the question's id."""
    meta: Meta | None = Field(default=None, alias="_meta", exclude_if=is_none)
    """MCP's `_meta` extension bag."""
