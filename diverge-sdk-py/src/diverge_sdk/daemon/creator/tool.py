"""A tool as a creator."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict, is_none
from diverge_sdk.daemon.key.owner import Owner

__all__ = ["Tool", "TOOL", "Record", "Dependency", "RecordVariant", "DependencyVariant"]


class Record(Model):
    """A tool the client made from a template."""

    template: str
    """The template the tool was made from, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The tool's number among all tools of the client's ever made from
    that template: the index its list item carries. The template and the
    index name the tool once and for all."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """The tool's name, as its create gave it, if it gave one. Absent
    when it had none."""


class Dependency(Model):
    """A dependency tool, running from a template an agent's program
    declared."""

    template: str
    """The dependency template it runs from, by id."""
    owner: Owner
    """Whose it is: see `key.Owner`."""


class RecordVariant(Strict):
    """`{"record":{...}}`."""

    record: Record


class DependencyVariant(Strict):
    """`{"dependency":{...}}`."""

    dependency: Dependency


Tool = RecordVariant | DependencyVariant
"""A tool of the client's that made something: one the client made from
a template, named once and for all by its template and its index, and
by its name as it was called; or a dependency tool, named once and for
all by the template it runs from and whose it is. A connected tool makes
nothing. Externally tagged on the wire, snake case: `{"record":{...}}`
or `{"dependency":{...}}`, beside the creator's own `type`."""

TOOL: TypeAdapter[RecordVariant | DependencyVariant] = TypeAdapter(Tool)
