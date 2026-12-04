"""What a client can ask a provider for.

Each of these is one or more SCOPES: a request that opens one, whatever
channels either side needs inside it, and the answer that comes back on
channel `0`.

| endpoint | scopes |
|----------|--------|
| `containers` | run an agent or a tool server in a container; serve a subtree of a container live |
| `images` | list the images in the caller's Store, and keep the listing; examine one; build one; push one without building it; make one of the platforms of several; send one to a registry; destroy one; ask whether one image can be supplied, and read it |
| `volumes` | list what a provider offers, and keep the listing; examine one; read, write or walk one; serve one's files live; ask how large one may be made; make one; ask how far one may grow; resize it; destroy it |
| `daemons` | accept connections from other daemons; connect to another daemon; list the announced identities; listen for the messages sent to the caller; send one message; announce the caller |
| `info` | ask what a provider is: its version, and what it does |
| `capacity` | ask how much the caller may still use |
| `expose` | ask for the base URL the caller's exposures are beneath; expose one path beneath it |

# The tags

Every request names itself with one byte at the front of its payload.
The frame layer never reads it, so this is the only thing telling one
request from another.

| tag | request |
|-----|---------|
| `0` | `containers.agents.run` |
| `1` | `containers.tools.run` |
| `2` | `containers.fuse_serve` |
| `3` | `volumes.list` |
| `4` | `volumes.stat` |
| `5` | `volumes.read` |
| `6` | `volumes.write` |
| `7` | `volumes.filetree` |
| `8` | `volumes.fuse_serve` |
| `9` | `volumes.create_capacity` |
| `10` | `volumes.create` |
| `11` | `volumes.edit_capacity` |
| `12` | `volumes.edit` |
| `13` | `volumes.delete` |
| `14` | `images.list` |
| `15` | `images.stat` |
| `16` | `images.build` |
| `17` | `images.push` |
| `18` | `images.merge` |
| `19` | `images.publish` |
| `20` | `images.delete` |
| `21` | `images.read` |
| `22` | `info` |
| `23` | `capacity` |
| `24` | `daemons.accept` |
| `25` | `daemons.connect` |
| `26` | `daemons.list` |
| `27` | `daemons.listen` |
| `28` | `daemons.message` |
| `29` | `daemons.announce` |
| `30` | `expose.url` |
| `31` | `expose.run` |

Thirty-two, grouped by endpoint and ordered within it. Nothing derives
meaning from adjacency: tags are handed out where a scope belongs
conceptually, and a scope removed takes its value with it. This table is
the whole allocation; each request states its own value and points
here. `ClientRequest` is the same table as a type: one kind per row, in
tag order, plus `invalid` for a payload that is none of them.

# One open at a time

Seven scopes are held at most one of each per connection: the
whole-connection views `volumes.list`, `images.list`, `daemons.list`
and `daemons.accept`, the two messaging scopes, `daemons.listen` and
`daemons.message`, and `daemons.announce`. The rules:

1. **One at a time.** On one connection, at most one scope of each of
   the seven is open at a time.
2. **Refused, not queued.** A request opening a second while the first
   is open is answered with exactly one response, the endpoint's
   `already_open`, and the finish follows it. Nothing else is done for
   it.
3. **Open until its finish.** A scope counts as open from the server
   reading its request until the server sends its finish.
4. **Free before the finish.** The server lets the scope go before it
   sends the finish, so a client that reads the finish and opens
   another at once is never refused.
5. **Per endpoint, per connection.** The seven are independent of one
   another, and of every other connection. `daemons.accept` and
   `daemons.listen` are also one per identity: an accept or a listen
   under an identity that holds one on another connection is
   `already_open` as well.

An `expose.run` is none of the seven: one connection holds any number
of them open at once, each exposing a path of its own.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .client_request import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        capacity as capacity,
        containers as containers,
        daemons as daemons,
        expose as expose,
        images as images,
        info as info,
        volumes as volumes,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(
        __name__, ("capacity", "containers", "daemons", "expose", "images", "info", "volumes")
    )
