"""One identity presented, and the other end held to its key."""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address
from typing import TYPE_CHECKING

from .identities import Identities
from .name import Name
from .own import VALID_FOR
from .verify import KeySets

if TYPE_CHECKING:
    from diverge_sdk.wire.handshake.authenticator import Judged, Presented
    from diverge_sdk.wire.handshake.peer import Peer

__all__ = ["Presenter"]

_KEYS_FOR = 60 * 60
"""How long a key set is held, in seconds, where its issuer names no
`max-age`."""


class Presenter:
    """The handshake's side of a program that dials as one identity and
    admits nobody -- a command line, an app: a `wire.handshake`
    `Authenticator`. The rules, the Rust's:

    1. **Presenting.** The identity's access token, good for at least
       `VALID_FOR`, refreshed as the identities' rule 4 says, and the
       identity's key on this host, which the token is bound to.
    2. **Verifying.** The other end's token is verified against its
       issuer's keys, and must be bound to a key; the handshake then
       holds the other end to that key. So the other end is whoever its
       token says, and not merely whoever holds a copy of the token.
    3. **Expecting.** Where the program was told which identity to
       expect -- see `expecting` -- the token must be that identity's:
       its issuer is the only one trusted, and nothing is fetched for a
       token claiming another. A token of any other identity fails the
       handshake.
    4. **Expecting nobody.** Where it was told none, any identity whose
       token verifies is taken, whatever its issuer: the program knows
       it reached someone who is who they say, and not that it reached
       whom it meant. An address the program does not trust wants an
       identity to expect.

    A raise is a reason for the caller's log.
    """

    __slots__ = ("_identities", "_name", "_key_sets", "_expected")

    def __init__(self, identities: Identities, name: Name, expected: Peer | None = None, key_sets: KeySets | None = None) -> None:
        """`name`, presented from `identities`, expecting `expected` --
        rule 3 -- or nobody, rule 4; verifying by `key_sets`, or by a
        cache of its own that fetches with the identities' client."""
        self._identities = identities
        self._name = name
        self._expected = expected
        self._key_sets = key_sets if key_sets is not None else KeySets(_KEYS_FOR, identities.http)

    def expecting(self, expected: Peer | None) -> Presenter:
        """This presenter, expecting `expected` at the other end -- rule
        3 -- or nobody, rule 4. The two share their cache."""
        return Presenter(self._identities, self._name, expected, self._key_sets)

    async def present(self) -> Presented:
        """Rule 1."""
        from diverge_sdk.wire.handshake.authenticator import Presented

        token, key = await self._identities.presentation(self._name, VALID_FOR)
        return Presented(token=token.expose(), key=key.public(), signer=key)

    async def verify(self, token: str, address: IPv4Address | IPv6Address) -> Judged:
        """Rules 2 to 4. A token of another identity than the one
        expected raises `PermissionError`."""
        from diverge_sdk.wire.handshake.authenticator import Judged
        from diverge_sdk.wire.handshake.peer import Peer

        del address
        expected = self._expected
        verified = await self._key_sets.verify(token, lambda issuer: expected is None or expected.issuer == issuer, None)
        peer = Peer(issuer=verified.issuer, subject=verified.subject)
        if expected is not None and (expected.issuer, expected.subject) != (peer.issuer, peer.subject):
            raise PermissionError("the other end is not the identity expected there")
        return Judged(peer=peer, thumbprint=verified.thumbprint)

    async def abandon(self, peer: Peer) -> None:
        """Nothing is taken in `verify`, and nothing is let go."""
        del peer

    def __repr__(self) -> str:
        return f"Presenter({self._name}, expecting={self._expected!r})"
