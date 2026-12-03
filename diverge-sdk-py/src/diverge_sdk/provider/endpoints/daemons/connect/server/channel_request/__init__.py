"""The one channel the provider opens on a connect: carrying nothing,
answered with the connector's frames."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
