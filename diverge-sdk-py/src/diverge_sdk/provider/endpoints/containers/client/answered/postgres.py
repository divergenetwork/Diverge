"""The caller's half of a database connection: what the container
wrote, verbatim."""

from __future__ import annotations

from typing import Never

from diverge_sdk.shared.containers.postgres.response import frame as postgres

from .answered import Item, Refusal

__all__ = ["Postgres"]


def Postgres(payload: bytes) -> Item[bytes] | Refusal[Never]:
    """The bytes the container wrote, one piece per frame, never parsed;
    the finish is the container's socket ended. Nothing refuses."""
    return Item(postgres.decode(payload))
