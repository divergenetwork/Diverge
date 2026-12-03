"""The channels a caller opens on a provider.

The five every container scope has (leaving, the tree, a read, a write,
the caller's half of a database connection) and then this family's
own, the mount, and the caller's half of a daemon connection. See
`Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
