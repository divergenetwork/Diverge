"""What the provider opens on an accept: one channel per connection,
carrying who the connector is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
