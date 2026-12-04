"""Performing a requests listen: the exchange, rather than the
description of it.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403
from .responder import *  # noqa: F403

__all__ = ["OpenError", "ExecuteStream", "execute", "Responder", "RespondError", "RespondErrorKind"]  # noqa: F405

__getattr__, __dir__ = submodules(__name__, ())
