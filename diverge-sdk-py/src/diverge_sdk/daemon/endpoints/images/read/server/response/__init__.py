"""What the daemon sends on its read scope's main stream: one frame,
first — held, not found, forbidden, or the daemon's error — see
`Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
