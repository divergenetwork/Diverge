"""One issuer's key set, held."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

__all__: list[str] = []

REFETCH = 60.0
"""The least seconds between two fetches of one issuer's keys for a
`kid` they lack -- rule 5."""

Jwk = dict[str, Any]
"""One JSON Web Key of a set, as the issuer wrote it."""


@dataclass(frozen=True)
class Entry:
    """An issuer's key set, when it was fetched, and when it stops being
    fresh, both on the monotonic clock."""

    keys: tuple[Jwk, ...]
    fetched: float
    expires: float

    def find(self, kid: str) -> Jwk | None:
        """The key whose `kid` is `kid`."""
        for key in self.keys:
            if key.get("kid") == kid:
                return key
        return None

    def fresh(self, now: float) -> bool:
        """Whether the entry is fresh at `now`."""
        return now < self.expires

    def settles(self, kid: str, now: float) -> bool:
        """Whether the entry answers for `kid` at `now`: fresh and
        holding it, or fresh, lacking it, and fetched too lately to be
        fetched again for it."""
        return self.fresh(now) and (self.find(kid) is not None or now - self.fetched < REFETCH)
