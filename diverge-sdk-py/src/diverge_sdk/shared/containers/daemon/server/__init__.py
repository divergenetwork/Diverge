"""What the daemon sends: the server frames of the connection, on the
provider's half. `Frame` is a frame as it crosses a wire; `Owned` is
the same frame held, which here, where bytes are always owned, is the
same type."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .owned import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
