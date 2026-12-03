"""The filetree response: the tree, no such volume or path, a file at the
path, the volume held, forbidden, or a failure.

`Frame` is what a response frame holds. The tree is the provider
protocol's own `Node`s, carried as a `volumes.filetree` carries them."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
