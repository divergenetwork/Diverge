"""Create request data.

What a caller hands the daemon to create an agent under a name, in one
`daemon.create.Inner` shared with the tools create and flattened into
the `Frame`: the template the agent is made from, and what is the
agent's own beside it: a provider where the template names none,
`VolumeMount`s on the provider in effect, `FuseMount`s from whichever
providers hold them, and the name. `Provider` is the pin a template
carries: a provider and its volume mounts together. `Image` is the shape
a template and a tool name their image by (a digest, and the
`Reference`s under which its bytes may be fetched). The daemon's own
definitions, not the provider's container request."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .fuse_mount import *  # noqa: F403
from .image import *  # noqa: F403
from .provider import *  # noqa: F403
from .reference import *  # noqa: F403
from .volume_mount import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
