"""What a client's response frame carries on a push's prove channel."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.prove.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]

# `Frame` is `shared.containers.oci.prove.response.Frame`: the 32 bytes
# of the proof that the caller holds the image being pushed, here because
# this scope's answer lives here.
