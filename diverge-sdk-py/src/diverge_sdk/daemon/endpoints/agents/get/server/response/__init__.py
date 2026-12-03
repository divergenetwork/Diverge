"""The get response: the agent, no such agent, forbidden, or a failure.
The agent comes back as `agents.list.server.response.Agent`, the very
shape a list reports it in, defined beside the list and not repeated
here."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
