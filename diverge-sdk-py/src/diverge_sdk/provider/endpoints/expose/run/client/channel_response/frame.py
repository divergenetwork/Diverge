"""What a client's channel response frame carries on the provider's half
of a request."""

from __future__ import annotations

from diverge_sdk.shared.containers.frontend import output

__all__ = ["Frame", "FRAME", "encode", "decode"]

Frame = output.Frame
"""One frame of the response the connector gives a forwarded request:
exactly one `Head`, then zero or more `Body`; or one `Error` alone. The
form is the frontend's own `output`, unchanged."""

FRAME = output.FRAME

encode = output.encode
"""The frame's payload: `output.encode`."""

decode = output.decode
"""A frame out of its payload: `output.decode`."""
