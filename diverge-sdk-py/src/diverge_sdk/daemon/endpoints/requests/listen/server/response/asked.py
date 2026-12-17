"""A request, as a listener is sent it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.daemon.creator.creator import Creator
from diverge_sdk.daemon.endpoints.requests.id import RequestId
from diverge_sdk.shared.containers._content import ContentBlocks

__all__ = ["Asked"]


class Asked(Model):
    """One request made of the listener."""

    id: RequestId
    """What the request is known by: what an answer to it, and its
    withdrawal, name."""
    request: ContentBlocks
    """The request: its content, in order, as its creator wrote it. The
    daemon reads none of it."""
    respondable: bool
    """Whether the request takes an answer, as its creator said at its
    create. `False`: an answer the listener gives is not delivered, and
    the request stands until it is withdrawn."""
    from_: Creator = Field(alias="from")
    """Who made the request: an account, by its identity, or an agent or a
    tool, as the daemon names a party — see `Creator`. Whom an answer goes
    to."""
