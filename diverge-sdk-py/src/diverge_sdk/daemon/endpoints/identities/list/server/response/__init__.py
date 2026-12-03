"""The identities list response: the identities, each with its tags,
forbidden, or a failure."""


from diverge_sdk._lazy import submodules

from .identity import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
