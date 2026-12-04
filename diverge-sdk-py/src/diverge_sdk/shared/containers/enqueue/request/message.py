"""One message of a batch."""

from __future__ import annotations

from diverge_sdk._model import Model

from ..._content import ContentBlocks

__all__ = ["Message"]


class Message(Model):
    """One message: the key and the content. An enqueue's `Request`
    carries these, in order, and so do the two calls the proxy makes of
    them inside the container (a `run` and an `enqueue`), so the message
    is one type from the caller to the agent's program."""

    key: str
    """The caller's handle on the message: what each of its user parts
    carries back, so the log credits its sender. Not unique (two
    messages may share one) and not read by the provider or the proxy,
    which carry it and nothing else."""
    content: ContentBlocks
    """The message's content, in order."""
