"""One option of a choice."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Strict, is_none

from .._content import ContentBlocks

__all__ = ["ChoiceOption"]


class ChoiceOption(Strict):
    """One option of a `Choice` question: its value, and perhaps a
    description. No other member."""

    value: str
    """The option's name, text alone: what its probability is keyed by
    in the answer."""
    description: ContentBlocks | None = Field(default=None, exclude_if=is_none)
    """What the option means, as content parts, in order. Absent, the
    value says it all."""
