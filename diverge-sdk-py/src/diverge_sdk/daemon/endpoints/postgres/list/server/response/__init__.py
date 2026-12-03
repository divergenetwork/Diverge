"""The postgres list response: the connections, one each, forbidden, or a
failure. `Frame` is what a response frame holds — one `Connection`,
forbidden, or a failure; the connection is defined beside the family."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
