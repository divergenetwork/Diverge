"""Which routes a remote daemon's record may be reached by."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.endpoints.providers.ip import Ip
from diverge_sdk.shared.identity import Identity

if TYPE_CHECKING:
    from diverge_sdk.daemon.endpoints.providers.daemons.list.server.response.via import Via

__all__ = ["Routes"]


class Routes(Model):
    """The routes a record lets the daemon reach its remote by, out of the
    `Via`s the listings hold for it: three filters, each optional, their
    members beside the record's own. The rules:

    1. **Absent is no filter.** A filter not given, or given as an empty
       list, lets every route through; a record with none reaches the
       remote by any route. The two are one record: its `DaemonId` hashes
       them alike.
    2. **Within a filter, any entry.** A route passes `providers` when its
       provider is one of them, `ips` when its IP is in one of them — see
       `Ip.contains` — and `addresses` when its dial target is exactly one
       of them.
    3. **Across filters, all.** A route is let through only when it passes
       every filter given.
    4. **Empty is absent.** A filter given as an empty list is no filter,
       as rule 1 says: there is no filter that lets nothing through.
    5. **Addresses need a dial.** A route whose provider did not dial the
       remote has no address, and passes no `addresses` filter.
    6. **Filters, not checks.** Nothing here is checked when the record is
       added or edited: a provider named need not be connected, and the
       filters are applied to the listings as they stand at each connect."""

    providers: list[Identity] | None = Field(default=None, exclude_if=is_none)
    """The providers it may be reached through, by identity. Absent, or
    empty, any."""
    ips: list[Ip] | None = Field(default=None, exclude_if=is_none)
    """The IPs, or blocks, its connection to that provider may be at. Absent,
    or empty, any."""
    addresses: list[str] | None = Field(default=None, exclude_if=is_none)
    """The dial targets that provider may have dialled it at — each a
    `host:port` or a URL, as the provider's configuration writes it.
    Absent, or empty, any, a route the provider did not dial among them."""

    def admits(self, via: Via) -> bool:
        """Whether `via` is let through: rules 1 to 5."""
        # Rules 1 and 4: absent and empty alike are no filter.
        provider = not self.providers or via.provider in self.providers
        ip = not self.ips or any(allowed.contains(via.ip) for allowed in self.ips)
        address = not self.addresses or (via.address is not None and via.address in self.addresses)
        return provider and ip and address
