"""What a client's channel request frame carries on an expose run
scope."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.cancel import Cancels, scope
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Request", "REQUEST", "CANCEL", "CANCELS", "encode", "decode"]


class Request(Strict):
    """The connector's half of a request the provider forwarded, quoting
    its id. Tag `0`.

    The id follows the tag as four bytes, big-endian. What comes back on
    the channel is the request's body (its `Body` frames, then its
    `End`) and then the finish; a finish that no `End` precedes is the
    caller gone. An id that names no request in flight, or one whose
    half is open already, is finished at once with no response."""

    request: int = Field(ge=0, le=0xFFFFFFFF)


Frame = Request | Literal["cancel"]
"""What the connector asks the provider for while it exposes. A payload
leads with one byte saying which, and the rest is that variant's own
bytes.

| tag | asks for |
|-----|----------|
| `0` | `Request` |
| `1` | `"cancel"` |

`"cancel"` cancels the exposure. It carries nothing, and is the scope's
cancel, as `wire.cancel` states one: it needs no room, the provider
acts on it where it arrives, and this channel is answered with a bare
finish; the scope finishes, the exposure ends, and every request in
flight on it is dropped."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

REQUEST = 0
"""Tag for `Request`."""
CANCEL = 1
"""Tag for `"cancel"`."""

_REQUEST_ID_LEN = 4

CANCELS: Cancels = scope(CANCEL)
"""What the request says of cancels: `"cancel"` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """The tag, then the id as four bytes big-endian for a `Request`."""
    if isinstance(frame, Request):
        return tagged(REQUEST, frame.request.to_bytes(_REQUEST_ID_LEN, "big"))
    return tagged(CANCEL)


def decode(data: bytes) -> Frame:
    """A channel request out of its bytes. An id that is not four bytes
    is the `body` error."""
    tag, rest = split_tag(data)
    if tag == REQUEST:
        if len(rest) != _REQUEST_ID_LEN:
            raise DecodeError("body")
        return Request(request=int.from_bytes(rest, "big"))
    if tag == CANCEL:
        return "cancel"
    raise DecodeError("unexpected_tag", tag)
