"""What a provider sends on a volume listing: the volumes, the word that
the listing is whole, every change after, or why it cannot list."""

from diverge_sdk._lazy import submodules

from .volume import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
