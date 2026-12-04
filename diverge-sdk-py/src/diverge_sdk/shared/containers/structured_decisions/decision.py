"""One structured decision, as it is handed to an agent."""

from __future__ import annotations

from diverge_sdk._model import Model

from .._content import ContentBlocks
from .question import Question

__all__ = ["Decision"]


class Decision(Model):
    """One structured decision: the key, the content, and the
    questions. It is one type from the caller to the agent's program:
    an enqueue carries it, and so does the run the proxy starts with it
    inside the container."""

    key: str
    """The caller's handle on the decision: what the chunk that marks
    its start carries back, so the log credits its sender. Not read by
    the provider or the proxy, which carry it and nothing else."""
    content: ContentBlocks
    """The prompt's content, in order, as a chat message's is."""
    questions: list[Question]
    """The questions, in order: see `Question`."""
