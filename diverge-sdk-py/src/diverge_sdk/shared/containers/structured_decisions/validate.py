"""What a decision's questions are held to."""

from __future__ import annotations

from collections.abc import Sequence

from mcp_types import ContentBlock, TextContent

from .question import ChoiceVariant, NoulVariant, ScoreVariant

__all__ = ["Invalid", "real", "validate"]


class Invalid(ValueError):
    """Why a list of questions is not valid: the question it is about,
    by its id (empty where it is about the list itself) and the reason,
    in words."""

    question: str
    """The id of the question at fault, or empty."""
    reason: str
    """What is wrong with it."""

    def __init__(self, question: str, reason: str) -> None:
        super().__init__(reason if not question else f"question `{question}`: {reason}")
        self.question = question
        self.reason = reason

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Invalid) and (other.question, other.reason) == (self.question, self.reason)

    def __hash__(self) -> int:
        return hash((self.question, self.reason))


def real(content: Sequence[ContentBlock]) -> bool:
    """Whether `content` says anything: at least one part that is not a
    text part with no text. The rules:

    1. A text part whose text is the empty string does not count.
    2. A text part with any text counts, whitespace alone included:
       nothing is trimmed.
    3. Every part that is not text counts (an image, audio, a resource,
       a link) whatever it holds."""
    return any(not isinstance(block, TextContent) or block.text != "" for block in content)


def validate(questions: Sequence[NoulVariant | ChoiceVariant | ScoreVariant]) -> None:
    """Hold `questions` to what a decision's questions must be, raising
    the first fault found, in the questions' order, as `Invalid`. The
    rules:

    1. There is at least one question.
    2. No question's id is empty, and no two questions share an id.
    3. Every question's instructions are `real`.
    4. A choice has at least two options. No option's value is empty,
       and no two options of one question share a value: the values key
       the answer. An option's description is absent, or `real`.
    5. A score has at least two levels, and every level is `real`."""
    # Rule 1.
    if not questions:
        raise Invalid("", "a decision has at least one question")
    ids: set[str] = set()
    for question in questions:
        # Rule 2.
        if not question.id:
            raise Invalid("", "a question's id is empty")
        if question.id in ids:
            raise Invalid(question.id, "the id is another question's too")
        ids.add(question.id)
        # Rule 3.
        if not real(question.instructions):
            raise Invalid(question.id, "the instructions are empty")
        if isinstance(question, ChoiceVariant):
            # Rule 4.
            if len(question.options) < 2:
                raise Invalid(question.id, "a choice has at least two options")
            values: set[str] = set()
            for option in question.options:
                if not option.value:
                    raise Invalid(question.id, "an option's value is empty")
                if option.value in values:
                    raise Invalid(question.id, "two options have the same value")
                values.add(option.value)
                if option.description is not None and not real(option.description):
                    raise Invalid(question.id, "an option's description is present and empty")
        elif isinstance(question, ScoreVariant):
            # Rule 5.
            if len(question.levels) < 2:
                raise Invalid(question.id, "a score has at least two levels")
            if any(not real(level) for level in question.levels):
                raise Invalid(question.id, "a level is empty")
