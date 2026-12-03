"""Performing the scope, rather than describing it: `execute` opens it
and hands back an `ExecuteStream` of what the provider sends, with the
`Cancel` that ends it.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .cancel import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_stream import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
