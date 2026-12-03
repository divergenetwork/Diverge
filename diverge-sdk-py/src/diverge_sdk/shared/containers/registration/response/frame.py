"""What a caller answers on a registration channel."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """Something did not deploy, and this says why. Tag `1`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Literal["deployed"] | ErrorVariant
"""Deployed, or not: the whole answer to a `Request`, and one frame is
all there is. A channel carrying one of these finishes immediately
after.

```text
[0]                  deployed: every dependency runs
[1][error JSON ...]  not deployed, and why
```

A deploy carries nothing after its tag: the provider needs no id of a
tool container, since the caller wires them. A refusal carries the
caller's own words (a dependency that did not deploy, a permission it
will not hold the program to) which the run's error carries on."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DEPLOYED = 0
ERROR = 1


def encode(frame: Frame) -> bytes:
    """A tag, and, for the error alone, its JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(DEPLOYED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == DEPLOYED:
        return "deployed"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
