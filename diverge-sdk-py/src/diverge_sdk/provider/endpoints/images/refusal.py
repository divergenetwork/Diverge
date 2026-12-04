"""The refusals the handlers answer on their own, without asking the
manager: a digest the caller owns no image by, and a build that ended
without saying how."""

from __future__ import annotations

from diverge_sdk.shared.error import Error

__all__ = ["unknown", "unfinished"]


def unknown(digest: str) -> Error:
    """The error for a digest the caller owns no image by: the manager
    answered none.

    `{"kind":"image","error":"no image `sha256:...` in the Store"}`"""
    return {"kind": "image", "error": f"no image `{digest}` in the Store"}


def unfinished() -> Error:
    """The error for a build whose stream ended without the image built,
    the word that there was no room, or an error: the provider's build
    said nothing of how it ended, and nothing is known to exist.

    `{"kind":"build","error":"the build ended without a result"}`"""
    return {"kind": "build", "error": "the build ended without a result"}
