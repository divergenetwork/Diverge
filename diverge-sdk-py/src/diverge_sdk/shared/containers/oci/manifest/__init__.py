"""A manifest by digest: one request naming the digest, answered with one
frame (the manifest's media type and its bytes) then the finish, or the
empty finish for a digest not held. An index is a manifest like any
other."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
