"""What a provider sends back for an expose url: the base URL, or the
refusal."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
