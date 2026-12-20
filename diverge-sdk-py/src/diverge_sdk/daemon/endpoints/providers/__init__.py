"""Providers: the records of the providers the daemon works with.

A provider is where containers run and volumes live. Which providers
the daemon works with is its records', kept in its database: one per
provider `Identity`, each with the `Direction` its connection is made
in — the provider dials the daemon, from the IPs it may, or the daemon
dials it — and whether it is enabled. The rules:

1. **By identity.** Whichever end dialled, the mutual handshake
   establishes the provider's identity, and the daemon works with a
   provider only when that identity has an enabled record whose
   direction is the one the connection was made in.
2. **One connection.** The daemon holds at most one connection per
   provider identity at a time.
3. **Changes take effect at once.** `add` dials an outgoing provider;
   `edit` closes the connection only when the record's `ips` no
   longer admit its source address; `enable` dials or admits it again;
   `disable` stops the dial, refuses a dial in, closes the connection,
   and takes down every run on it, each run's log keeping the reason.
4. **A delete stops nothing.** `delete` forgets only a disabled
   provider that no agent, tool or template is pinned to or mounts the volumes
   of; its volumes' tags go with it.
5. **A provider carries nothing between daemons.** A provider runs
   this daemon's containers, keeps its volumes and its images, and
   exposes its tools. Another daemon is not reached through one: see
   `daemon.endpoints.daemons`.

`get` answers one provider by its identity, and `list` lists them,
each with where the daemon stands with it; `tag` and `untag` change
their tags.

# Where the daemon stands with each

A list or a get reports the daemon's `Status` with the provider: no
connection; one the daemon uses, with the version and the capabilities
the provider answered its `info` ask, cached for the connection's
life; or one the daemon holds open and never uses, the provider's
version not being the daemon's. The daemon asks a provider nothing its
capabilities exclude, and counts it connected only once the answer is
cached. Beside the status, an item carries the provider's latest
`capacity` answer, which the daemon polls for and caches; a list kept
open hears each new answer as the item changed."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .direction import *  # noqa: F403
from .ip import *  # noqa: F403
from .status import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        add as add,
        delete as delete,
        disable as disable,
        edit as edit,
        enable as enable,
        get as get,
        list as list,
        tag as tag,
        untag as untag,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("add", "delete", "disable", "edit", "enable", "get", "list", "tag", "untag",))
