"""The list response: the identities, one value each, or a failure.

`Frame` is what a response frame holds — one `Listed`, forbidden, or a
failure. `Listed` is what one is, and `Via` one route to it."""

from diverge_sdk._lazy import submodules

from .listed import *  # noqa: F403
from .frame import *  # noqa: F403
from .via import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
