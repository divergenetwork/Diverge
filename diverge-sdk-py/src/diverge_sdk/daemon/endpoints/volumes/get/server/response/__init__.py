"""The get response: the volume, no such volume, forbidden, or a failure.

`Frame` is what a response frame holds. The volume comes back as
`Volume`, the very shape a list reports it in, defined beside the list
and not repeated here."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
