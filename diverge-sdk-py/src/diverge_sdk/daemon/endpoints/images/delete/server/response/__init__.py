"""The delete response: deleted, in use, a platform not held, none,
unsupported, forbidden, or a failure.

`Frame` is what a response frame holds."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
