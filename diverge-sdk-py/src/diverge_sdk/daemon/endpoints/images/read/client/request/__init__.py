"""Image oci request data: the image, and the daemons not to ask — see
`Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
