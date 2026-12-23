"""What a server's channel response frame carries for a hold."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """The tool could not be started, and nothing is held: rule 2 of
    `Frame`. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Literal["held"] | ErrorVariant
"""The answer to a `"hold"` (see `client.channel_request.Frame`):
exactly one frame, then nothing until the channel's finish.

A payload leads with one byte saying which: `0` for `"held"`, which
carries nothing; `1` for `error`, which carries its JSON after it. The
rules:

1. **`"held"` is the tool running, and held.** The civilization sends it once
   the tool's container is up, started for the hold where it was down.
   From it to the channel's finish the tool is held as a tool is by an
   agent of its own civilization's that holds its tools: nothing stops it for
   want of use.
2. **`error` is nothing held.** The tool could not be started. The
   finish follows it, and whoever still wants the tool held asks again.
3. **The finish is the hold's end**, whoever ended it: the client, by
   the hold's cancel; or the civilization by itself, the tool's run having
   ended under the hold. A finish with nothing before it is a hold the
   civilization did not serve."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

HELD = 0
ERROR = 1


def encode(frame: Frame) -> bytes:
    """A tag, and for the error alone that variant's own JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(HELD)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then for the error its JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == HELD:
        return "held"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
