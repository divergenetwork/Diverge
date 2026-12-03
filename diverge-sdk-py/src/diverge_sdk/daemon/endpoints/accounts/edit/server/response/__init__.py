"""The edit response: edited, with a new key when a credential was set,
no such account, no such role, the name or identity in use, the
account left alone, forbidden, or a failure."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
