"""What a client's response frame carries on a push's manifest channel."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.manifest.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]

# `Frame` is `shared.containers.oci.manifest.response.Frame`: a manifest
# of the image being pushed, with its media type, here because this
# scope's answer lives here.
