"""Edit request data.

What a caller hands the daemon to change a volume: which one, and the
`Patch` to its `Editable` members, the size and the mode."""

from diverge_sdk._lazy import submodules

from .editable import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
