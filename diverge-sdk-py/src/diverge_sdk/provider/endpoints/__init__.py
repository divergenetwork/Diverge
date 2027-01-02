"""What a client can ask a provider for.

Each of these is one or more SCOPES: a request that opens one, whatever
channels either side needs inside it, and the answer that comes back on
channel `0`.

| endpoint | scopes |
|----------|--------|
| `containers` | run an agent or a tool server in a container |
| `images` | list the images in the caller's Store, and keep the listing; push one; make one of the platforms of several; send one to a registry; destroy one; ask whether one image can be supplied, and read it |
| `info` | ask what a provider is: its version, and what it does |
| `capacity` | ask how much the caller may still use |
| `generation` | state which of the caller's connections are its own now, and have the provider end those of a generation before |

# The tags

Every request names itself with one byte at the front of its payload.
The frame layer never reads it, so this is the only thing telling one
request from another.

| tag | request |
|-----|---------|
| `0` | `containers.agents.run` |
| `1` | `containers.tools.run` |
| `2` | unused |
| `3` | unused |
| `4` | unused |
| `5` | unused |
| `6` | unused |
| `7` | unused |
| `8` | unused |
| `9` | unused |
| `10` | unused |
| `11` | unused |
| `12` | unused |
| `13` | unused |
| `14` | `images.list` |
| `15` | unused |
| `16` | unused |
| `17` | `images.push` |
| `18` | `images.merge` |
| `19` | `images.publish` |
| `20` | `images.delete` |
| `21` | `images.read` |
| `22` | `info` |
| `23` | `capacity` |
| `24` | `generation` |
| `25` | unused |
| `26` | unused |
| `27` | unused |
| `28` | unused |
| `29` | unused |
| `30` | unused |
| `31` | unused |

Eleven, grouped by endpoint and ordered within it: the two container
scopes, the six of `images`, then `info`, `capacity` and `generation`.
`2` through `13`, `15` and `16` stand unused, and
so do `25` through `31`: a provider carries nothing between civilizations,
and a civilization dials another itself, and serves its tools to the public itself.
`generation` took the lowest unused value, `24`, by rule 3 below.

Nothing derives meaning from adjacency, which `info` is the proof of:
it is the one a client asks FIRST and it sits near the end. The
grouping is for whoever reads the table. The rules of a value:

1. **A value is a request's for good.** No request's value changes,
   whatever is added or removed around it.
2. **A request removed leaves its value unused.** The value is not
   handed to the request after it, and a payload that leads with it is
   no request: see `ClientRequest`'s `invalid`.
3. **A request added takes an unused value**, the lowest there is,
   before one past the last.

This table is the whole allocation; each request states its own value
and points here. `ClientRequest` is the same table as a type: one kind
per request, in tag order, plus `invalid` for a payload that is none
of them.

# One open at a time

One scope is held at most once per connection: the whole-connection view
`images.list`. The rules:

1. **One at a time.** On one connection, at most one scope of it is open at a
   time.
2. **Refused, not queued.** A request opening a second while the first
   is open is answered with exactly one response, the endpoint's
   `already_open`, and the finish follows it. Nothing else is done for
   it: nothing is listed.
3. **Open until its finish.** A scope counts as open from the server
   reading its request until the server sends its finish.
4. **Free before the finish.** The server lets the scope go before it
   sends the finish, so a client that reads the finish and opens another at once
   is never refused.
5. **Per connection.** It is independent of every other
   connection.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .client_request import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        capacity as capacity,
        containers as containers,
        generation as generation,
        images as images,
        info as info,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(
        __name__, ("capacity", "containers", "generation", "images", "info")
    )
