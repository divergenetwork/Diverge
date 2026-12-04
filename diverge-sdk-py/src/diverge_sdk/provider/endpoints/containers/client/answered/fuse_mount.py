"""Whether a mount is made."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.fuse_mount.response import frame as fuse_mount

from .answered import Item, Refusal

__all__ = ["FuseMount"]


def FuseMount(payload: bytes) -> Item[fuse_mount.Frame] | Refusal[Never]:
    """The provider's one answer to a mount asked for while the container
    runs, whole: made, or why not, the proxy's error included. The frame
    is the answer, its error included: nothing refuses the ask apart from
    what it says."""
    return Item(fuse_mount.decode(payload))
