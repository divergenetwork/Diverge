"""Over the database: the one thing of its kind.

The daemon serves exactly one database into its containers, so a grant
over it names nothing and reaches no narrower than the whole: on the
wire a bare array of the `Action`s held,
`{"postgres":["get","connections"]}`, and holding the action is the
whole of it, as it is for a making action. `Permission` is that array as
a type."""

from diverge_sdk._lazy import submodules

from .action import *  # noqa: F403
from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
