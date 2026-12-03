"""What a provider sends back for an info request: one frame, once, the
version and the capabilities."""

from diverge_sdk._lazy import submodules

from .capabilities import *  # noqa: F403
from .connections_capabilities import *  # noqa: F403
from .containers_capabilities import *  # noqa: F403
from .discovery_capabilities import *  # noqa: F403
from .expose_capabilities import *  # noqa: F403
from .frame import *  # noqa: F403
from .images_capabilities import *  # noqa: F403
from .messages_capabilities import *  # noqa: F403
from .volume_capabilities import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
