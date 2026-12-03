"""The disconnect response: deleted, no such account, the account in use,
forbidden, or a failure."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
