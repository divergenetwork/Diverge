"""The postcard forms the daemons family's frames share: an identity, and
an IP address. Not a barrel's: the frames import it by path, as a Rust
frame calls `postcard` on the type it holds.

The rules, as serde's postcard writes them:

1. An `Identity` is its two strings in order, `issuer` then `subject`,
   each a varint length and its UTF-8.
2. An `IpAddr` is not human-readable here, so it is an enum: the
   variant's index as a varint, `0` for V4 and `1` for V6, then the
   address's octets as they are, four or sixteen, with no length. As
   JSON it is the address's text, as Rust's `Display` writes it.
"""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address

from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire import postcard

from diverge_sdk.provider.endpoints._postcard import PostcardError, Reader

__all__ = ["write_identity", "read_identity", "write_ip", "read_ip"]

_V4 = 0
_V6 = 1


def write_identity(writer: postcard.Writer, identity: Identity) -> None:
    """An identity, postcard: `issuer`, then `subject`."""
    writer.string(identity.issuer).string(identity.subject)


def read_identity(reader: postcard.Reader) -> Identity:
    """An identity out of postcard."""
    issuer = reader.string()
    subject = reader.string()
    return Identity(issuer=issuer, subject=subject)


def write_ip(writer: postcard.Writer, ip: IPv4Address | IPv6Address) -> None:
    """An IP address, postcard: the variant's index, then its octets."""
    writer.varint(_V4 if isinstance(ip, IPv4Address) else _V6).raw(ip.packed)


def read_ip(reader: Reader) -> IPv4Address | IPv6Address:
    """An IP address out of postcard; an index that is neither variant
    is the `varint` error."""
    variant = reader.varint()
    if variant == _V4:
        return IPv4Address(reader.raw(4))
    if variant == _V6:
        return IPv6Address(reader.raw(16))
    raise PostcardError("varint")
