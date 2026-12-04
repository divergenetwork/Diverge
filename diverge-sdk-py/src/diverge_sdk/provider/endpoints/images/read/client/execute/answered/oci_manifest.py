"""The manifest answer, read."""

from __future__ import annotations

from typing import Never

from diverge_sdk.provider.client.oci_store import Manifest
from diverge_sdk.shared.containers.oci.manifest.response import frame as response

from ......containers.client.answered.answered import Item, Refusal

__all__ = ["OciManifest"]


def OciManifest(payload: bytes) -> Item[Manifest] | Refusal[Never]:  # noqa: N802 - the Rust's marker
    """The one frame of a manifest channel: the media type and the bytes,
    as the store holds a manifest."""
    frame = response.decode(payload)
    return Item(Manifest(media_type=frame.media_type, body=frame.body))
