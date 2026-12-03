"""The list response: the volumes, one each, forbidden, or a failure.

`Frame` is what a response frame holds — one `Volume`, forbidden, or a
failure. `Volume` is what one is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .volume import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
