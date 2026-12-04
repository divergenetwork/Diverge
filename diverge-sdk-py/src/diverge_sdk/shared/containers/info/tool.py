"""A tool's image's document."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictBool

from diverge_sdk._model import Strict
from diverge_sdk.shared.description import Description
from diverge_sdk.shared.error import JsonValue

from .mode import Mode
from .scope import Scope

__all__ = ["Tool"]

U64 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


def _is_false(flag: object) -> bool:
    return flag is False


class Tool(Strict):
    """The document of an image whose program is a tool: its `type` is
    `tool`. A tool's image is used in either of two ways, and the image
    does not say which:

    1. **As a standalone tool**, made by hand from a tool template and
       attached to the agents it serves. Its `Scope` is not read: every
       standalone tool is one container of its own.
    2. **As a dependency tool**, declared by an agent's program at its
       registration, see `dependencies`. Its `Scope` says how far the
       tool is shared.

    One image may be used both ways at once. Its `Mode` is read in
    both. It has no `chat` and no `structured_decisions`, which are an
    agent's: a frontmatter that states either, whatever its value, is
    not this document."""

    type: Literal["tool"] = "tool"
    name: str
    """The image's own name, as its author states it: see `Agent.name`."""
    description: Description
    """What the image is, in one line: see `Agent.description`."""
    schema_: JsonValue = Field(alias="schema")
    """The JSON Schema of the image's arguments: see `Agent.schema_`."""
    memory: U64
    """The memory the image's program needs, in BYTES: see
    `Agent.memory`, which this is, member for member."""
    disk: U64
    """The bytes the image's program needs to write, in BYTES: see
    `Agent.disk`, which this is, member for member."""
    mode: Mode
    """How every tool made from the image is kept running: lazy or
    eager. See `Mode`. Required."""
    scope: Scope
    """How far a dependency tool made from the image is shared: one per
    agent, or one for all. See `Scope`. Required of every tool's image,
    and not read where the image is made into a standalone tool."""
    frontend: StrictBool = Field(default=False, exclude_if=_is_false)
    """Whether the program serves a frontend beneath `/frontend`: `True`
    only where the frontmatter says so. Absent, `False`."""
    api: StrictBool = Field(default=False, exclude_if=_is_false)
    """Whether the program serves an API beneath `/api`: `True` only
    where the frontmatter says so. Absent, `False`."""
    body: str
    """Everything after the closing `---` line, verbatim: leading blank
    lines, trailing newline and all."""
