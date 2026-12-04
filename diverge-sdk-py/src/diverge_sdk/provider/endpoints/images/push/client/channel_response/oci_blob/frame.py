"""What a client's response frame carries on a push's blob channel."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.blob.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]

# `Frame` is `shared.containers.oci.blob.response.Frame`: one piece of a
# blob of the image being pushed, verbatim, here because this scope's
# answer lives here. No tag and no length: the channel's finish ends the
# blob.
