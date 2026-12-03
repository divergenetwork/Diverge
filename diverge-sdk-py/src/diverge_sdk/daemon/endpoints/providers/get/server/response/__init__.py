"""The get response: the provider, no such provider, forbidden, or a
failure. The provider comes back as `Provider`, the very shape a list
reports it in, defined beside the list and not repeated here."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
