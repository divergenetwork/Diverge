"""The list response: the providers, one value each, or a failure.

`Frame` is what a response frame holds — one `Provider`, forbidden, or
a failure. `Provider` is what one is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .provider import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
