"""Naming an agent, a tool, a connected tool, a dependency tool or a
volume: by its name, or once and for all.

Every request that acts on an agent or a tool of the caller's names it
one of two ways, chosen on each request. By its NAME, as its create gave
it, if it gave one: the name names it now, and is free again once that
one is deleted. Or by its TEMPLATE and its INDEX, the number its list
item carries among all ever made from that template: the pair names it
once and for all, is given to nothing else ever, and names it still
after it is deleted, when a request naming it that way finds nothing.
These are the variants of `Agent` and of `Tool`, one JSON object each,
told apart by their members: `{"name":...}`,
`{"template":...,"index":...}`. An object carrying members of both is
malformed.

A connected tool (another daemon's standalone tool, held here) is named
by `ConnectedStandaloneTool`: by its NAME, or by the DAEMON it is on, the
TOOL there (a `RemoteTool`: its template and index there, never its
name) and its INDEX among all held from that tool. A name is unique
across the daemon's standalone and connected tools together.

A dependency tool is named by `Dependency`: the TEMPLATE it runs from,
by id, and its `Owner`. A volume is named one way only, by `Volume`: the
provider that holds it and the name that provider lists it under.

A name is optional, so the once-and-for-all forms are the ones that
always work."""

from diverge_sdk._lazy import submodules

from .agent import *  # noqa: F403
from .remote_tool import *  # noqa: F403
from .connected_standalone_tool import *  # noqa: F403
from .owner import *  # noqa: F403
from .dependency import *  # noqa: F403
from .tool import *  # noqa: F403
from .volume import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
