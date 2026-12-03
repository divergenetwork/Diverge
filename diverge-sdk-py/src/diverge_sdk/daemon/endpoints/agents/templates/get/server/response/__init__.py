"""The get response: the template, no such template, forbidden, or a
failure. The template comes back as
`agents.templates.list.server.response.Listed`, the very shape a list
reports it in, defined beside the list and not repeated here."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
