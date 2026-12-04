"""A blob by digest: one request naming the digest, answered with the
blob's bytes as any number of frames, each appending, then the finish;
zero frames is a digest not held. A config and a layer are both blobs."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
