"""The answer, or why there is none."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .answer import Answer

__all__ = ["Frame", "FRAME", "AnswerVariant", "ErrorVariant", "encode", "decode"]


class AnswerVariant(Strict):
    """What the program said. Tag `0`."""

    answer: Answer


class ErrorVariant(Strict):
    """It said nothing that can be read as an answer, and this is why. Tag
    `1`."""

    error: shared_error.Error


Frame = AnswerVariant | ErrorVariant
"""The program's answer, or why it gave none. A payload leads with one
byte saying which, and the rest is that variant's own JSON."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ANSWER = 0
ERROR = 1


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON."""
    if isinstance(frame, AnswerVariant):
        return tagged(ANSWER, json(frame.answer))
    return tagged(ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == ANSWER:
        return AnswerVariant(answer=parse(Answer, rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
