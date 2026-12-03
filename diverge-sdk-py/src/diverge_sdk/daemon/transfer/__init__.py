"""Where a transfer lands.

A transfer (an agent's, a tool's, a volume's) copies a file or a
directory out of its source into a `Destination`: a path in an agent's
container, a path in a tool's, a path in a dependency tool's, or a path
in a volume, and the bytes never reach the client. The destination is
one shape for all, defined here."""

from diverge_sdk._lazy import submodules

from .destination import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
