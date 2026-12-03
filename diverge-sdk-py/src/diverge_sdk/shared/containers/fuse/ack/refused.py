"""Why a mutation did not happen, owned."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from .frame import ErrorVariant

__all__ = ["Refused", "REFUSED"]

Refused = Literal["read_only"] | ErrorVariant
"""A mutation the caller did not make: the owned form of the two
refusing kinds of an ack `Frame`, which a caller's server answers with
and the answering side turns into the frame. `"read_only"`: the volume
behind the mount is read only, so no change is made there, and none is
faked; the program sees a read-only filesystem. `ErrorVariant`: it did
not happen, and this says why, for a reader rather than a program."""

REFUSED: TypeAdapter[Literal["read_only"] | ErrorVariant] = TypeAdapter(Refused)
