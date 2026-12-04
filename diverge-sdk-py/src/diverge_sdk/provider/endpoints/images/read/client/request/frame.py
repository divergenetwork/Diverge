"""What a client's request frame carries for a read scope."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.shared.containers.oci.has.request import request as has
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = has.Request
"""Open a read scope on a provider: the question whether it can supply
the ONE image this request names (the `Image`, its digest and the
references under which its bytes may be fetched, as the shared `oci.has`
request carries it) and, where it can, a scope to ask on channels for
that image's manifests, blobs, proof, document and icons.

The digest is the image's identity and a reference is only a locator. A
provider asks a referenced registry only where it is configured with it.
The tag, then the shared request's JSON, which is exactly the image's:
`{"digest":...,"references":[...]}`, `references` absent when there are
none. A newtype in the Rust, so its JSON form is the image's own."""

TAG = 21
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the image's JSON."""
    return tagged(TAG, has.encode(frame))


def decode(data: bytes) -> Frame:
    """The tag checked, then the image parsed."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return has.decode(rest)
