"""Performing a message, rather than describing it: `execute` opens the
scope and hands back the `Sending`, whose `wait` reads the one answer
and whose `Cancel` ends it.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .cancel import *  # noqa: F403
from .execute import *  # noqa: F403
from .sending import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
