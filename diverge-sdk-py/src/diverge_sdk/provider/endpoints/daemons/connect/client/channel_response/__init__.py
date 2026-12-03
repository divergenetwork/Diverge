"""What the connector answers on the provider's channel: its client
frames."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
