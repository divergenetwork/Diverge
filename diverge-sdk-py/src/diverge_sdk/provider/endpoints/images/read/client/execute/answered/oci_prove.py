"""The prove answer, read."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.oci.prove.response import frame as response

from ......containers.client.answered.answered import Item, Refusal

__all__ = ["OciProve"]


def OciProve(payload: bytes) -> Item[bytes] | Refusal[Never]:  # noqa: N802 - the Rust's marker
    """The one frame of a prove channel: the 32 bytes of the proof. A
    frame of any other length does not parse."""
    return Item(response.decode(payload))
