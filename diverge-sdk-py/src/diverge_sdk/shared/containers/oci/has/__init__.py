"""Whether the caller holds an image, and under what name: asked only on
runs, by the provider of the caller, before it asks for anything of the
image. The ask is the run's own image; the answer is one frame (the
byte `0`, not held, or the byte `1` and a name) then the finish; the
empty finish is not held. The name is a label the provider puts in the
reference of the one pull it serves the image for, and never stores.
Holding is proven by `prove`, not by this."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
