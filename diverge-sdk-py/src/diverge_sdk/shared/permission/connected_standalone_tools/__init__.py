"""Grants over connected tools.

What a dependency tool template may ask over connected tools - other
daemons' standalone tools, held here - in the shapes `permission`
states: `Make`, the action that brings one into being; `Over`, the
actions over those that exist, reaching all, the agent's attached ones,
those listed, or by tags; and `Permission`, one grant's worth of either,
or of tagging. The daemon's grants over connected tools are made of the
same `Make` and `Over`."""

from diverge_sdk._lazy import submodules

from .key import *  # noqa: F403
from .listed import *  # noqa: F403
from .make import *  # noqa: F403
from .over import *  # noqa: F403
from .within import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
