"""The channels a provider opens on a caller during a run.

Seventeen: six the provider asks on its own account (the registration
among them, carrying no dependencies, which only an agent container
declares), eleven it relays from the container. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
