"""What a server's response frame carries for a detach."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    The attachment is as it was. See `shared.error.Error` for why it
    says so little."""

    error: shared_error.Error


Frame = Literal["detached", "no_tool", "no_template", "forbidden"] | ErrorVariant
"""A detach's answer: the tool is detached from the agent, no tool or no
template is the one named, or a failure.

A detach is one question and one reply, so there is exactly one of these
per scope, before the finish that ends it. A payload leads with one byte
saying which — `0` for `detached`, `1` for `no_tool`, `2` for
`no_template`, `3` for `forbidden`, `4` for `error` — and only the error
carries anything after it.

# Two answers, one failure

`no_tool` and `no_template` are ANSWERS: the daemon looked, and one of
the names is nobody's, so nothing was changed and nothing is retried —
the caller has a wrong name. An active agent is detached from as an idle
one is. An `error` is the absence of an answer: the daemon could not
detach the tool, for whatever reason it knows, and the attachment is as
it was.

# Forbidden

`forbidden` is an answer every endpoint has: the account the request is
served for — the connection's — or the tool the request came from holds
no grant allowing what the request asks over what it names, and nothing
changed. Where the answer is a stream it comes as an error does: exactly
one, with nothing before it, then the finish. Nothing is retried. See
`grant`.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case, over its payload — `{"found":…}`, `{"error":…}` — and a bare
variant the string alone — `"not_found"`. The wire is the tag byte and
the payload, never this.

The bare answers:

- `"detached"`: The tool is not attached to the template. Tag `0`.
- `"no_tool"`: No connected tool of the caller's is the one named;
  nothing was changed. Tag `1`.
- `"no_template"`: No agent template of the daemon's has the id; nothing
  was changed. Tag `2`.
- `"forbidden"`: The account the request is served for holds no grant
  allowing it; nothing changed. Tag `3`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DETACHED = 0
"""Tag for `detached`."""
NO_TOOL = 1
"""Tag for `no_tool`."""
NO_TEMPLATE = 2
"""Tag for `no_template`."""
FORBIDDEN = 3
"""Tag for `forbidden`."""
ERROR = 4
"""Tag for `error`."""

_BARE = {"detached": DETACHED, "no_tool": NO_TOOL, "no_template": NO_TEMPLATE, "forbidden": FORBIDDEN}
"""The tag of each bare answer."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DETACHED:
        return "detached"
    if tag == NO_TOOL:
        return "no_tool"
    if tag == NO_TEMPLATE:
        return "no_template"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
