"""One tool, once and for all."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict, is_none
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.reference.remote_tool import RemoteTool

from .owner import Owner

__all__ = [
    "Tool",
    "TOOL",
    "Record",
    "ConnectedStandalone",
    "Dependency",
    "RecordVariant",
    "ConnectedStandaloneVariant",
    "DependencyVariant",
]

_U64 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class Record(Model):
    """A standalone tool on record, made by a create from a template."""

    template: str
    """The template it was made from, by id."""
    index: _U64
    """Its number among all tools of the caller's ever made from that
    template, as its list item carries it."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """Its name, as its create gave it, if it gave one. Absent when it
    has none."""


class ConnectedStandalone(Model):
    """A connected tool: another daemon's standalone tool, held here."""

    daemon: DaemonId
    """The daemon the tool is on, by the ID of this daemon's record of
    it, as the create named it."""
    tool: RemoteTool
    """The tool on that daemon, by its template and its index there, as
    the create named it: see `reference.RemoteTool`."""
    index: _U64
    """Its number among all connected tools of the caller's ever held
    from that daemon's tool, as its list item carries it."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """Its name, as its create gave it, if it gave one. Absent when it
    has none."""


class Dependency(Model):
    """A dependency tool: running from a template an agent's program
    declared, lazy or eager."""

    template: str
    """The dependency template it runs from, by id: the hash of the
    template's canonical bytes."""
    owner: Owner
    """Whose it is: see `Owner`."""


class RecordVariant(Strict):
    """`{"record":{...}}`."""

    record: Record


class ConnectedStandaloneVariant(Strict):
    """`{"connected_standalone":{...}}`."""

    connected_standalone: ConnectedStandalone


class DependencyVariant(Strict):
    """`{"dependency":{...}}`."""

    dependency: Dependency


Tool = RecordVariant | ConnectedStandaloneVariant | DependencyVariant
"""One tool of the caller's, once and for all: a standalone tool on
record, by the template it was made from and its index; a connected
tool, by the daemon it is on, the tool there and its index (each with
its name beside when it has one); or a dependency tool, by the template
it runs from and whose it is. Externally tagged on the wire, snake case:
`{"record":{...}}`, `{"connected_standalone":{...}}` or
`{"dependency":{...}}`.

A connected tool is no record of the `standalone_tools` family: it is
another daemon's standalone tool, held here, and what names it once and
for all is the daemon, the tool as that daemon names it, and its index
among all held from that tool. A dependency tool is no record of either
family: it runs from a dependency template an agent's program declared,
and what names it once and for all is its template's id and its
`Owner`."""

TOOL: TypeAdapter[RecordVariant | ConnectedStandaloneVariant | DependencyVariant] = TypeAdapter(Tool)
