"""What the connector answers the provider's half of a request with:
the response, one frame per channel response. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
