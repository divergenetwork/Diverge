"""Create request data. What a caller hands the daemon to create a
role: its name, a description and its grants."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
