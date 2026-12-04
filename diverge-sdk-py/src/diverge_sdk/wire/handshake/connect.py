"""The connector's half."""

from __future__ import annotations

import hmac
from ipaddress import IPv4Address, IPv6Address

from ..connection import Connection
from ..frame.auth import Answer, AuthError, Offer, Proof
from .authenticator import Authenticator, Judged, Presented
from .error import Error
from .exchange import Offered
from .frame import receive, send
from .handshook import Handshook
from .thumbprint import thumbprint
from .transcript import proven, seals, signed, transcript

__all__ = ["connect"]


async def connect(connection: Connection, authenticator: Authenticator, address: IPv4Address | IPv6Address) -> Handshook:
    """The handshake, from the end that dialled; see the rules in
    `wire.handshake`:

    1. This end's token, its key and its signer, from `authenticator`,
       and two one-time key pairs made for this connection, an X25519
       pair and an ML-KEM-1024 pair. Their public halves, the identity
       key and the token are sent as the connection's first frame.
    2. The connectee's frame is read: its one-time X25519 key, its
       ciphertext, its identity key, its signature, its token.
    3. That token is verified by `authenticator`, `address` being the
       connectee's. Its issuer need not be this end's.
    4. The connectee's identity key is the one its token names: its
       thumbprint is the token's.
    5. The connectee's signature is checked against that key, over the
       transcript.
    6. The shared secret is agreed: the ciphertext decapsulated, and the
       X25519 secret computed. An X25519 secret that is all zero ends
       the handshake.
    7. This end's signature over the transcript is sent as its last
       handshake frame.
    8. The connection is sealed with no await after the proof is sent:
       what this end sends under the connector's key, what it receives
       under the connectee's.

    A failure after step 3 accepted the connectee is reported to
    `authenticator` as `abandon`ed. Every failure is the handshake
    `Error`, with nothing sent after it; the caller closes the
    connection, and the close is the whole answer."""
    # Step 1.
    try:
        presented: Presented = await authenticator.present()
    except Exception as cause:
        raise Error("present", str(cause)) from cause
    offered = Offered()
    ours = offered.exchange()
    encapsulation = offered.encapsulation()
    send(connection, Offer(ours, encapsulation, presented.key, presented.token).encode())
    # Step 2.
    payload = await receive(connection)
    try:
        answer = Answer.decode(payload)
    except AuthError as cause:
        raise Error("malformed", str(cause)) from cause
    # Step 3.
    try:
        judged: Judged = await authenticator.verify(answer.token, address)
    except Exception as cause:
        raise Error("refused", str(cause)) from cause
    said = transcript(ours, encapsulation, answer.exchange, answer.ciphertext, presented.token, answer.token)
    # Steps 4 to 8: any failure lets go of what step 3 took.
    try:
        if not hmac.compare_digest(thumbprint(answer.key), judged.thumbprint):
            raise Error("key")
        if not proven(said, "connectee", answer.key, answer.signature):
            raise Error("signature")
        shared = offered.agree(answer.exchange, answer.ciphertext)
        if shared is None:
            raise Error("exchange")
        connector, connectee = seals(said, shared)
        try:
            signature = await presented.signer.sign(signed(said, "connector"))
        except Exception as cause:
            raise Error("present", str(cause)) from cause
        # Steps 7 and 8, with nothing awaited between.
        send(connection, Proof(signature).encode())
        connection.seal(connector, connectee)
        return Handshook(connection, judged.peer)
    except BaseException:
        await authenticator.abandon(judged.peer)
        raise
