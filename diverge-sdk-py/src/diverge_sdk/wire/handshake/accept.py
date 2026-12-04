"""The connectee's half."""

from __future__ import annotations

import hmac
from ipaddress import IPv4Address, IPv6Address

from ..connection import Connection
from ..frame.auth import Answer, AuthError, Offer, Proof
from .authenticator import Authenticator, Judged, Presented
from .error import Error
from .exchange import Exchange
from .frame import receive, send
from .handshook import Handshook
from .thumbprint import thumbprint
from .transcript import proven, seals, signed, transcript

__all__ = ["accept"]


async def accept(connection: Connection, authenticator: Authenticator, address: IPv4Address | IPv6Address) -> Handshook:
    """The handshake, from the end that accepted; see the rules in
    `wire.handshake`:

    1. The connector's first frame is read: its one-time key, its
       identity key and its token.
    2. That token is verified by `authenticator`, `address` being the
       connector's.
    3. The connector's identity key is the one its token names: its
       thumbprint is the token's.
    4. This end's token, its key and its signer, from `authenticator`
       (the one identity it answers as, whatever the connector's
       issuer), and a one-time key pair made for this connection. The
       pair's public half, the identity key, this end's signature over
       the transcript, and the token are sent as this end's one
       handshake frame.
    5. The connector's last handshake frame is read: its signature,
       checked against the connector's identity key, over the
       transcript.
    6. The shared secret is agreed. A one-time key that is no point of
       the curve ends the handshake.
    7. The connection is sealed: what this end sends under the
       connectee's key, what it receives under the connector's. The keys
       are drawn before the answer is sent, and the sealing takes hold
       from the message after the proof; nothing is sent until the proof
       is checked.

    A failure after step 2 accepted the connector is reported to
    `authenticator` as `abandon`ed. Every failure is the handshake
    `Error`, with nothing sent after it: a connector this end does not
    accept earns no frame. The caller closes the connection, and the
    close is the whole answer."""
    # Step 1.
    payload = await receive(connection)
    try:
        offer = Offer.decode(payload)
    except AuthError as cause:
        raise Error("malformed", str(cause)) from cause
    # Step 2.
    try:
        judged: Judged = await authenticator.verify(offer.token, address)
    except Exception as cause:
        raise Error("refused", str(cause)) from cause
    # Steps 3 to 7: any failure lets go of what step 2 took.
    try:
        if not hmac.compare_digest(thumbprint(offer.key), judged.thumbprint):
            raise Error("key")
        try:
            presented: Presented = await authenticator.present()
        except Exception as cause:
            raise Error("present", str(cause)) from cause
        exchange = Exchange()
        ours = exchange.public
        said = transcript(offer.exchange, ours, offer.token, presented.token)
        try:
            signature = await presented.signer.sign(signed(said, "connectee"))
        except Exception as cause:
            raise Error("present", str(cause)) from cause
        # Step 6, drawn before the answer is sent: the proof that answers
        # it is the last frame in the clear, and the connection is sealed
        # from the message after it on, however soon that message follows.
        shared = exchange.agree(offer.exchange)
        if shared is not None:
            # Step 7.
            connector, connectee = seals(said, shared)
            connection.seal_after_next(connectee, connector)
        send(connection, Answer(ours, presented.key, signature, presented.token).encode())
        # Step 5.
        last = await receive(connection)
        try:
            proof = Proof.decode(last)
        except AuthError as cause:
            raise Error("malformed", str(cause)) from cause
        if not proven(said, "connector", offer.key, proof.signature):
            raise Error("signature")
        if shared is None:
            raise Error("exchange")
        return Handshook(connection, judged.peer)
    except BaseException:
        await authenticator.abandon(judged.peer)
        raise
