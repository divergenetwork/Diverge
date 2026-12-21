"""One remote daemon, as this daemon records it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.daemon._time import UtcDateTime
from diverge_sdk.daemon.creator.creator import Creator
from diverge_sdk.shared.identity import Identity

from .id import DaemonId

__all__ = ["Daemon", "key"]


class Daemon(Model):
    """One remote daemon this daemon reaches: a record of one account of ours
    there. The rules:

    1. **The ID** is how a relay, and an agent's listing of a tool the
       remote runs, name it: the hash of
       `daemon` and `identity` — see `DaemonId.of` — so neither ever
       changes. The description, the address and the tags do.
    2. **The remote** is `daemon`, the identity the remote daemon answers
       a handshake as. Several records may name the same remote: each is
       another account of ours there.
    3. **Ours** is `identity`, the identity this daemon presents to it,
       one of the host's, from whatever issuer: it need not be the
       remote's.
    4. **Reached** by dialling `address`, over a pool of connections the
       daemon keeps to it: see the rules of `daemons`."""

    id: DaemonId
    """The ID: what it reaches and as whom, hashed. Unique among the records."""
    description: str
    """What it is, in the caller's words; empty where none was given."""
    daemon: Identity
    """The remote daemon, by the identity it answers as."""
    identity: Identity
    """The identity this daemon presents to it: our account there."""
    address: str
    """Where it is dialled: `host:port`, or a URL with a scheme of its
    own, as the caller wrote it. Empty where none was given: the remote
    is not reached until one is."""
    tags: list[str]
    """The tags on it, sorted."""
    created: UtcDateTime
    """When it was added."""
    creator: Creator
    """Who added it."""
    connections: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """How many connections this daemon has open to it now: those it
    keeps, whether or not anything uses them, and `0` while the remote
    is not reached or the record has no address."""


def key(daemon: Daemon) -> DaemonId:
    """Keyed by the ID: see `shared.listing.Keyed`."""
    return daemon.id
