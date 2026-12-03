"""One provider, as the daemon holds it."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.creator.creator import Creator
from diverge_sdk.daemon.endpoints.providers.status import Status
from diverge_sdk.shared.announcement import Announcement
from diverge_sdk.shared.identity import Identity

from .frame import Frame

__all__ = ["Provider"]


class Provider(Model):
    """One provider the daemon keeps a record of: its identity, the direction
    its connection is made in — its members beside the record's own, under
    `direction` — what the daemon announces itself with there, whether it
    accepts other daemons and hears messages through it, whether it is
    enabled, what it is in the caller's words and its tags, who made the
    record and when, and where the daemon stands with it now — and,
    connected, what the provider answered its `info` and `capacity` asks."""

    identity: Identity
    """The provider's identity: the `(issuer, subject)` its token establishes
    in the handshake."""
    # FLATTEN Direction HERE
    announcement: Announcement
    """Whether the daemon announces itself on it, and with what: see
    `Announcement`. `true` or a text, the daemon holds its
    `daemons.announce` open there while connected, by which its
    `daemons.list` lists the daemon. `false`, it does not."""
    accept_daemons: bool
    """Whether the daemon accepts connections from other daemons through it:
    holds its `daemons.accept` open while connected."""
    messageable: bool
    """Whether the daemon listens for messages on it: holds its
    `daemons.listen` open while connected."""
    enabled: bool
    """Whether the daemon works with it: dials it, or admits it."""
    description: str
    """What it is, in the caller's words — the operator's note, which the
    provider never sees; empty where none was given."""
    tags: list[str]
    """The tags on it, sorted."""
    created: datetime
    """When the record was made."""
    creator: Creator
    """Who made it."""
    status: Status
    """Where the daemon stands with it now: see `Status`."""
    capacity: Frame | None = Field(default=None, exclude_if=is_none)
    """The provider's latest answer to the daemon's `capacity` ask, as the
    daemon cached it: see `Frame`. Absent until the provider has answered
    once, and whenever the status is not `connected`."""
