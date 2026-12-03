"""One question of a structured decision."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict

from .._content import ContentBlocks
from .choice_option import ChoiceOption

__all__ = ["Question", "QUESTION", "NoulVariant", "ChoiceVariant", "ScoreVariant"]


class NoulVariant(Strict):
    """A single number: nothing beside the id and the instructions.
    Answered by `Noul`."""

    type: Literal["noul"] = "noul"
    id: str
    """The question's id: what its answer is keyed by."""
    instructions: ContentBlocks
    """What is asked, as content parts, in order."""


class ChoiceVariant(Strict):
    """One among options. Answered by `Choice`, a probability
    for each option's value."""

    type: Literal["choice"] = "choice"
    id: str
    """The question's id: what its answer is keyed by."""
    instructions: ContentBlocks
    """What is asked, as content parts, in order."""
    options: list[ChoiceOption]
    """The options, in order: see `ChoiceOption`."""


class ScoreVariant(Strict):
    """A place along levels. Answered by `Score`, a probability
    for each level."""

    type: Literal["score"] = "score"
    id: str
    """The question's id: what its answer is keyed by."""
    instructions: ContentBlocks
    """What is asked, as content parts, in order."""
    levels: list[ContentBlocks]
    """The levels, in order, each content parts describing it."""


Question = Annotated[NoulVariant | ChoiceVariant | ScoreVariant, Field(discriminator="type")]
"""One question: its id, its kind, what it asks, and what its kind
adds. Internally tagged by `type`, snake case: `"noul"`, `"choice"`,
`"score"`. Every kind has `id` and `instructions`; a choice adds
`options` and a score adds `levels`, and no kind has any other member.
The variants are `NoulVariant`, `ChoiceVariant` and `ScoreVariant`:
the plain names are the answers'.

The id is the caller's, and is the key its `Answer` comes back under.
What makes a list of questions valid is `validate`'s to say."""

QUESTION: TypeAdapter[NoulVariant | ChoiceVariant | ScoreVariant] = TypeAdapter(Question)

