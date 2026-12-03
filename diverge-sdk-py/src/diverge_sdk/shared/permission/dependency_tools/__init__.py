"""Grants over dependency templates.

What a dependency tool template may ask over dependency templates and
the tools running from them, in the shapes `permission` states: `Over`,
the actions over those that exist, reaching all, the agent's attached
ones, those listed, or by tags; and `Permission`, one grant's worth of
them, or of tagging. There is nothing to make: a dependency template
comes to be by an agent's registration, which no grant over this kind
allows or refuses. The daemon's grants over dependency templates are
made of the same `Over`."""

from diverge_sdk._lazy import submodules

from .key import *  # noqa: F403
from .listed import *  # noqa: F403
from .over import *  # noqa: F403
from .within import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
