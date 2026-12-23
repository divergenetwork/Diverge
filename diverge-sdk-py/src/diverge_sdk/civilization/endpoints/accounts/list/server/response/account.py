"""One account, as the civilization holds it."""

from __future__ import annotations


from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk.civilization.creator.creator import Creator
from diverge_sdk.shared.identity import Identity

__all__ = ["Account", "key"]


def _not(value: bool) -> bool:
    """`skip_serializing_if = "std::ops::Not::not"`: skipped when
    false."""
    return not value


class Account(Model):
    """One account: its identity, what it is for, the roles it holds,
    whether a client is connected as it now, its tags, when it was
    created and by whom, and whether the civilization's configuration names it
    an administrator. A list sends them oldest created first, the
    administrators the configuration names with no account of their own
    after them.

    An administrator with no account of its own is listed all the same:
    `admin` true, nothing to say of roles, tags or what it is for, and no
    `created` or `creator`, since the configuration made it and not a
    request."""

    identity: Identity
    """The identity the account is: the `(issuer, subject)` a client's
    token establishes."""
    description: str | None = Field(default=None, exclude_if=is_none)
    """What the account is for, as its create or edit said. Absent,
    none."""
    roles: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The roles it holds, by name, sorted bytewise. Absent when
    empty."""
    connected: bool
    """Whether a client is connected as it now."""
    last_connected: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time the first connection now up was
    made, if one is; the time the last one ended, if not; absent for an
    account never connected as."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has
    not taken off. Absent when empty."""
    created: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When the create made it, an RFC 3339 timestamp in UTC. Absent for
    an administrator with no account of its own."""
    creator: Creator | None = Field(default=None, exclude_if=is_none)
    """Who created it: one `Creator`, the direct maker. Absent for an
    administrator with no account of its own."""
    admin: bool = Field(default=False, exclude_if=_not)
    """Whether the civilization's configuration names the identity an
    administrator, holding every grant there is. Absent, `False`."""


def key(account: Account) -> tuple[str, str]:
    """Keyed by the identity, which does not change while it is listed:
    see `shared.listing.Keyed`."""
    return (account.identity.issuer, account.identity.subject)
