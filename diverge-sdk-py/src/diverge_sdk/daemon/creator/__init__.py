"""Who made a thing: the client, an agent, or a tool.

Everything the daemon holds for a caller (an agent, a tool, a template
of either kind) was made by somebody: by the client itself, over an
endpoint, or by an agent or a tool of the client's, through the daemon.
Every list item carries that one maker as its `creator`, a `Creator`; a
user part of a message carries the one that sent it as its `sender`, the
same shape. Only the direct maker is carried: the maker's own maker is
on the maker's list item, and the lineage is read one item at a time,
as far back as it goes, to the client.

A creator is named once and for all, so that what it made still says so
after the creator is deleted and after its name is given to another: an
`Agent` by its template and its index, a `Tool` by its template and its
index (or, a dependency tool, by the template it runs from and whose it
is), the `Client` by its identity. The name is carried beside, when the
create gave one. A connected tool makes nothing and is never a creator.

Every list narrows by creator: a request naming creators matches what
was made by any one of them, directly."""

from diverge_sdk._lazy import submodules

from .agent import *  # noqa: F403
from .client import *  # noqa: F403
from .tool import *  # noqa: F403
from .creator import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
