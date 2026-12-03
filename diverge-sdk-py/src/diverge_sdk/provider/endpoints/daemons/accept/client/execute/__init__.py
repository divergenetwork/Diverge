"""Performing an accept, rather than describing it.

`execute` opens the scope, reads the identity the daemon accepts under,
and hands back the `Accepting` held; every connection announced from
then on is handed to the `Acceptor` and carried both ways on its own.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .accepting import *  # noqa: F403
from .execute import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
