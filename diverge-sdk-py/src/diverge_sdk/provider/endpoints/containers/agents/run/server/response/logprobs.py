"""Per-token log probabilities.

There is no `Logprobs` wrapper. The old shape had one so a single chunk
could carry `content` and `refusal` token lists side by side; here the
chunk's own `type` already says which it is, so a bare list of tokens
is the whole of it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

__all__ = ["Logprob", "TopLogprob"]

U8 = Annotated[int, Field(ge=0, le=0xFF)]


class TopLogprob(Model):
    """An alternative the model considered at one position."""

    token: str
    """The token as text."""
    bytes: list[U8] | None
    """The token's raw bytes. See `Logprob.bytes`."""
    logprob: float | None
    """Its log probability, when the provider reports one."""


class Logprob(Model):
    """One token, and what the model thought of it."""

    token: str
    """The token as text."""
    bytes: list[U8] | None
    """The token's raw bytes, for tokens that are not valid UTF-8 on
    their own: a multi-byte character split across two tokens leaves
    each half unrepresentable as text."""
    logprob: float
    """The log probability the model assigned it. A decimal in the Rust,
    written as a JSON number (its float form)."""
    top_logprobs: list[TopLogprob]
    """What the model nearly chose instead, at this position. Empty when
    alternatives were not requested."""
