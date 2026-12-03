"""The list response: the images, one each, forbidden, or a failure.

`Frame` is what a response frame holds — one `Image`, forbidden, or a
failure. `Image` is what one is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .image import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
