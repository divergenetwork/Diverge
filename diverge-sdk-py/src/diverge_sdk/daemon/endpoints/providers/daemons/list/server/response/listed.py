"""One identity listed, and the routes it was seen on."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.description import Description
from diverge_sdk.shared.identity import Identity

from .via import Via

__all__ = ["Listed", "key"]


class Listed(Model):
    """One identity announced on the daemon's providers, and every route to
    it: each connected provider it is announced on, with where. The rules:

    1. **The identity.** `issuer` and `subject` are the `(iss, sub)` under
       which the identity's connection to each listed provider was
       authorized: the same on every provider listed, since that is what
       makes it one item.
    2. **The routes.** One `Via` per connected provider whose own
       `daemons.list` holds the identity: the provider, the IP of the
       identity's connection to it, and the dial target when the provider
       dialled it. In order of provider — by issuer, then by subject —
       never empty, and never repeating a provider, since an identity
       holds one connection to a provider.
    3. **The announcements.** Every announcement the identity is listed
       with on those providers, each once: announcements that are equal
       are one entry, however many providers list it. In order, and never
       empty, since every provider that lists it lists it with one.
    4. **What it makes.** A `daemons` record of it names `issuer` and
       `subject` as its `daemon`: the remote it reaches, through any one
       of `providers` its filters let through."""

    issuer: str
    """The `iss` claim the identity's connections were authorized under."""
    subject: str
    """The `sub` claim."""
    providers: list[Via]
    """Every route to it, in order of provider."""
    announcements: list[Description]
    """Every distinct announcement text it is listed with, in order. Empty
    where it announced itself with no text everywhere."""

    def identity(self) -> Identity:
        """The identity alone."""
        return Identity(issuer=self.issuer, subject=self.subject)


def key(listed: Listed) -> Identity:
    """Keyed by the identity: see `shared.listing.Keyed`."""
    return listed.identity()
