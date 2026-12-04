"""What a daemons list says about one identity."""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address

from diverge_sdk._model import Model
from diverge_sdk.shared.description import Description
from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire import postcard

from diverge_sdk.provider.endpoints._postcard import Reader
from diverge_sdk.provider.endpoints.daemons._postcard import read_identity, read_ip, write_identity, write_ip

__all__ = ["Listed", "key", "write", "read"]


class Listed(Model):
    """An identity connected to the provider that holds a
    `daemons.announce` open, the announcement that scope carries, and
    where its connection is. The rules:

    1. **Fixed while listed.** Every member but `listening` is fixed for
       as long as the identity is listed: `ip` and `address` are the
       connection's, and `announcement` is the announce scope's. An
       identity that announces again, on the same connection or on a new
       one, is listed again.
    2. **The IP.** `ip` is the other end of the connection's socket: the
       IP a peer that dialled the provider dialled from, or the IP the
       provider reached a peer it dialled at.
    3. **The address.** `address` is the dial target the provider
       dialled the peer at (a `host:port` or a URL) as the provider's own
       configuration writes it, for a peer the provider dialled; absent
       for a peer that dialled the provider. It is a dial target, never
       an IP.
    4. **Listening.** `listening` is whether the identity has a
       `daemons.listen` open as the item is sent. It is the one member
       that changes while the identity is listed, and a listing tells its
       change by the identity alone: see `Frame`.
    5. **The announcement.** `announcement` is the text of the
       identity's open announce scope, exactly as its request carried
       it, and absent where the request carried none.

    On the wire, postcard: the members in this order, the identity its
    two strings, the options a byte and the value, `ip` its variant's
    index and its octets, `listening` one byte."""

    identity: Identity
    """The identity, `(iss, sub)`."""
    announcement: Description | None
    """The text it announced itself with, if any: rule 5."""
    ip: IPv4Address | IPv6Address
    """The other end of its connection's socket: rule 2."""
    address: str | None
    """Where the provider dialled it, when it did: rule 3."""
    listening: bool
    """Whether it listens for messages: rule 4."""


def key(listed: Listed) -> Identity:
    """Keyed by the identity: an identity holds at most one connection to
    a provider, and a connection at most one announce scope, so it is
    listed at most once."""
    return listed.identity


def write(writer: postcard.Writer, listed: Listed) -> None:
    """A listed identity, as postcard writes it."""
    write_identity(writer, listed.identity)
    writer.option(listed.announcement, lambda w, text: w.string(text))
    write_ip(writer, listed.ip)
    writer.option(listed.address, lambda w, text: w.string(text))
    writer.bool(listed.listening)


def read(reader: Reader) -> Listed:
    """A listed identity out of postcard; an announcement that is not a
    description is the `ValueError` pydantic raises."""
    identity = read_identity(reader)
    announcement = reader.option(lambda r: r.string())
    ip = read_ip(reader)
    address = reader.option(lambda r: r.string())
    listening = reader.bool()
    return Listed(identity=identity, announcement=announcement, ip=ip, address=address, listening=listening)
