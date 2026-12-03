"""The filetree response: the snapshot and the changes, one frame each,
no such dependency tool, forbidden, or a failure. A change is the provider
protocol's own `shared.filetree` frame, carried as it is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
