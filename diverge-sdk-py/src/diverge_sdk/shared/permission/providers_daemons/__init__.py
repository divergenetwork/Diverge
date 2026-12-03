"""Grants over the daemons reached through providers, naming no provider.

What a grant may ask through the daemon's providers of the daemons
connected to them, in the shape `permission` states for actions over
what exists: `Over`, the actions - listing the announced identities,
listening for messages, sending one - reaching the providers by their
tags, as a grant over `providers` does; and `Permission`, one grant's
worth of them. Nothing is made and nothing is tagged here: the records
are the providers', and the providers grant makes and tags them.

Its own files are flattened into it, so everything is named through this
module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .listed import *  # noqa: F403
from .over import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
