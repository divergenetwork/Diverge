"""Publish request data. What a caller hands the daemon to publish: the
parts, where they go, the tags, the credential, and what the image
made is kept as."""

from diverge_sdk._lazy import submodules

from .credential import *  # noqa: F403
from .frame import *  # noqa: F403
from .part import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
