"""The answer: the tree, as `shared.filetree.response` defines it,
re-exported."""

from diverge_sdk._lazy import submodules
from diverge_sdk.shared.filetree.response import *  # noqa: F403
from diverge_sdk.shared.filetree.response import json as json

__getattr__, __dir__ = submodules(__name__, ())
