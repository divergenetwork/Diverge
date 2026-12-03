"""A daemons list's frames: the identities listed, and the word that the
listing is whole."""

from diverge_sdk._lazy import submodules

from .listed import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
