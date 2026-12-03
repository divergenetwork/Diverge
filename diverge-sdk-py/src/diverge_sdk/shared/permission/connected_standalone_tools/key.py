"""One connected standalone tool, as a grant lists it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.reference.remote_tool import RemoteTool

__all__ = ["Key"]


class Key(Strict):
    """One connected standalone tool a grant reaches, by what names it
    once and for all on the daemon that holds it: the daemon the tool is
    on, the tool as that daemon names it, and its number among every
    connected tool ever held from that daemon's tool. No other member
    validates."""

    daemon: DaemonId
    """The daemon the tool is on, by the ID of the holding daemon's
    record of it."""
    tool: RemoteTool
    """The tool on that daemon, by its template and its index there, as
    the create named it. Compared, not read."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The tool's number among all connected tools ever held from that
    daemon's tool."""
