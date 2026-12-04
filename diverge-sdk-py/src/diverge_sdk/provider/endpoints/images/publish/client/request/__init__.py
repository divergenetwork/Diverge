"""Image publish request data: the image, where it goes, its tags, and
the credential."""

from diverge_sdk._lazy import submodules

from .credential import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
