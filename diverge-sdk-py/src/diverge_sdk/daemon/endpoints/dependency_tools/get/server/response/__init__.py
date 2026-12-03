"""The get response: the tool, no such tool, forbidden, or a failure.
The tool comes back as `dependency_tools.list.server.response.Listed`,
the very shape a list reports it in, defined beside the list and not
repeated here."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
