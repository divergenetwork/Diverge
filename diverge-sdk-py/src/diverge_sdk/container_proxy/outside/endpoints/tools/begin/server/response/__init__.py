"""What the proxy sends back on a begin: that it has begun, with what the
program declared, the container's activity, or a failure. See `Frame`,
and `Registered` for what `Begun` carries."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .registered import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
