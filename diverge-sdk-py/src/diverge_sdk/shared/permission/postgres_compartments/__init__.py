"""Grants over the database's compartments.

What a dependency tool template may ask over the compartments, in the
shapes `permission` states: `Over`, the actions over compartments,
reaching all, those listed, or by tags; and `Permission`, one grant's
worth of that, or of tagging. Nothing here makes a compartment: one is
on record when what it is of is made. The daemon's grants are made of
the same `Over`."""

from diverge_sdk._lazy import submodules

from .listed import *  # noqa: F403
from .over import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
