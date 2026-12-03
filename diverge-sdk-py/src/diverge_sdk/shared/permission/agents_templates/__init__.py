"""Grants over agent templates.

What a dependency tool template may ask over agent templates, in the
shapes `permission` states: `Make`, the actions that bring one into
being; `Over`, the actions over those that exist, reaching all, those
listed, or by tags; and `Permission`, one grant's worth of either, or of
tagging. The daemon's grants over agent templates are made of the same
`Make` and `Over`."""

from diverge_sdk._lazy import submodules

from .listed import *  # noqa: F403
from .make import *  # noqa: F403
from .over import *  # noqa: F403
from .within import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
