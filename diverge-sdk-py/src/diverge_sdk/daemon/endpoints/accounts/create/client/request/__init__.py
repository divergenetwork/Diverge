"""Create request data. What a caller hands the daemon to create an
account: its definition, a description and its roles."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
