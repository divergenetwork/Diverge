"""The tool on the other side."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.key.owner import Owner
from diverge_sdk.shared.containers.request.image import Image

__all__ = ["Tool", "TOOL", "Created", "Connected", "Dependency", "image"]

_Index = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class Created(Model):
    """A tool on record, made by a create from a template, run by this
    daemon."""

    kind: Literal["created"] = "created"
    image: Image
    """The image it was made from."""
    template: str
    """The template it was made from, by id."""
    index: _Index
    """Its number among all tools of the caller's ever made from that
    template, as its list item carries it."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """Its name, as its create gave it, if it gave one."""


class Connected(Model):
    """A connected tool on record, held from another daemon's standalone
    tool, which runs it."""

    kind: Literal["connected"] = "connected"
    image: Image
    """The image it was made from, as the daemon that runs it told on
    the connect."""
    template: str
    """The template it was made from, by id, as the daemon that runs it
    told on the connect."""
    index: _Index
    """Its number among all connected tools of the caller's ever held
    from that daemon's tool, as its list item carries it."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """Its name, as its create gave it, if it gave one."""
    daemon: DaemonId
    """The daemon that runs it, by the ID of this daemon's record of it,
    as the create named it."""


class Dependency(Model):
    """A dependency tool, run by this daemon from a template an agent's
    program declared."""

    kind: Literal["dependency"] = "dependency"
    image: Image
    """The image it was made from."""
    template: str
    """The dependency template it runs from, by id."""
    owner: Owner
    """Whose it is: see `daemon.key.Owner`."""


Tool = Annotated[Created | Connected | Dependency, Field(discriminator="kind")]
"""A tool, as the daemon attests it on the `_meta` of everything its
server answers: the result of each of the four exchanges, each tool of
a tools list, each resource of a resources list, each notification.
Tagged `kind`, three kinds, flat, each with the image the tool's
container was made from and the template it was made from. A created
tool and a connected tool are one shape told apart by the kind, the
connected one naming the daemon it is on besides. A created tool this
daemon ran (a `standalone_tools` tool) has the run request's image and
template. A connected tool (a `connected_standalone_tools` tool)
another daemon runs, and its image and its template are what that
daemon told in the `Connected` answer that opened the connect, once:
this daemon's stamp, not that daemon's, which is replaced. A
dependency tool this daemon ran from a template an agent's program
declared."""

TOOL: TypeAdapter[Created | Connected | Dependency] = TypeAdapter(Tool)


def image(tool: Created | Connected | Dependency) -> Image:
    """The image the tool's container was made from: every kind's."""
    return tool.image
