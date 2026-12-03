"""What a server's channel response frame carries on the connector's
half of a request."""

from __future__ import annotations

from diverge_sdk.shared.containers.frontend import input as frontend_input

__all__ = ["Frame", "FRAME", "encode", "decode"]

Frame = frontend_input.Input
"""One frame of the body of a forwarded request: zero or more `Body`,
then one `"end"`. The form is the frontend's own `input`, unchanged,
and the provider never sends its `"cancel"`: a finish of the channel
that no `"end"` precedes is the caller gone."""

FRAME = frontend_input.INPUT

encode = frontend_input.encode
"""The frame's payload: `input.encode`."""

decode = frontend_input.decode
"""A frame out of its payload: `input.decode`."""
