"""What the connector asks the provider for while it exposes: its half of a request, or the cancel."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
