"""The blob answer, read."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.oci.blob.response import frame as response

from ......containers.client.answered.answered import Item, Refusal

__all__ = ["OciBlob"]


def OciBlob(payload: bytes) -> Item[bytes] | Refusal[Never]:  # noqa: N802 - the Rust's marker
    """One frame of a blob channel: a piece of the blob, verbatim.
    Nothing here can fail: a piece is its bytes."""
    return Item(response.decode(payload))
