"""Login request data: the identity, the public client, and what the
token is asked for."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
