"""Create request data.

What a caller hands the daemon to create a tool under a name, in one
`daemon.create.Inner` shared with the agents create and flattened into
the `Frame`: the template the tool is made from, and what is the tool's
own beside it: a provider where the template names none, `VolumeMount`s
on the provider in effect, `FuseMount`s from whichever providers hold
them, and the name. `Provider` is the pin a template carries. The types
are the agents create's, named here as well: a tool container is made of
what an agent container is made of."""

from diverge_sdk._lazy import submodules
from diverge_sdk.daemon.endpoints.agents.create.client.request.fuse_mount import FuseMount as FuseMount
from diverge_sdk.daemon.endpoints.agents.create.client.request.provider import Provider as Provider
from diverge_sdk.daemon.endpoints.agents.create.client.request.volume_mount import VolumeMount as VolumeMount

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
