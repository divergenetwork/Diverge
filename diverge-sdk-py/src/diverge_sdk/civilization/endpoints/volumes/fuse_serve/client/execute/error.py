"""What a volume FUSE serve could not do."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.response.volume_mode import VolumeMode

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal[
    "send",
    "request",
    "closed",
    "frame",
    "unanswered",
    "misrouted",
    "response",
    "mounted",
    "fuse_served",
    "held",
    "volume_mode",
    "unsupported",
    "forbidden",
    "not_found",
    "civilization",
]
"""Why a volume FUSE serve did not open: the first seven the machinery's
(the request would not send or serialize, the connection ended before
the answer, a frame would not decode, the scope finished unanswered, a
frame that cannot answer a request, an answer that would not decode);
the rest each answer of the civilization's that is not `serving`."""

_MESSAGES: dict[ExecuteErrorKind, str] = {
    "send": "volumes fuse serve request could not be sent",
    "request": "volumes fuse serve request did not serialize",
    "closed": "the connection ended before the volumes fuse serve was answered",
    "frame": "frame did not decode",
    "unanswered": "the civilization could not serve the volume",
    "misrouted": "a frame that cannot open a fuse serve answered it",
    "response": "the volumes fuse serve answer did not decode",
    "mounted": "a running container has the volume",
    "fuse_served": "another fuse serve holds the volume",
    "held": "another operation has the volume to itself",
    "volume_mode": "the volume is in another mode than the fuse serve means",
    "unsupported": "the provider does not fuse serve a volume of that mode",
    "forbidden": "the account may not fuse serve the volume",
    "not_found": "the civilization knows no such provider, or the provider lists no such volume",
    "civilization": "the civilization would not serve the volume",
}


class ExecuteError(Exception):
    """A FUSE serve that did not open: the machinery's failures, and each
    answer of the civilization's that is not `serving`. `volume_mode` carries
    the `VolumeMode` refusal and `civilization` the civilization's error (or the
    provider's, in its own words) as `refusal`; the machinery's failures
    carry their cause as `__cause__`."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: VolumeMode | shared_error.Error | None
    """What the answer carried, where it carried anything."""

    def __init__(self, kind: ExecuteErrorKind, refusal: VolumeMode | shared_error.Error | None = None) -> None:
        message = _MESSAGES[kind]
        if isinstance(refusal, VolumeMode):
            message = f"the volume `{refusal.name}` is in mode `{refusal.mode}`, not the mode the fuse serve means"
        elif kind == "civilization":
            message = f"{message}: {refusal}"
        super().__init__(message)
        self.kind = kind
        self.refusal = refusal
