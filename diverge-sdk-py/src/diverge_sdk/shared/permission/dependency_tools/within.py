"""Every dependency tool, the agent's attached dependency tools, the dependency tools listed, or only these."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk.shared.permission.tags import Tags

from .listed import Listed

__all__ = ["Within", "WITHIN"]

Within = Annotated[Literal["any", "attached", "self"] | Listed | Tags, Field(union_mode="left_to_right")]
"""How far a grant over dependency tools reaches: every one there is, the
dependency tools attached to the agent holding the grant, the dependency
tools listed, or only those the `Tags` let through. Flat on the wire:
the string `"any"`, the string `"attached"`, the object
`{"tools":[...]}`, or the tags object as it is. `"attached"` names
nothing and reaches the dependency tools on the other side of an
attachment from the container that holds the grant, judged at every
request, whether or not any of them runs. For an agent, the dependency
tools its latest registration declared. Held by a tool's container it
reaches nothing: a tool is attached to agents, and no dependency tool is
attached to a tool. See `agents.Within` for the same word the other way.
`{"tools":[...]}` reaches exactly the dependency tools listed and no
other, whatever their tags or their attachments. An empty list reaches
nothing. `"self"` names nothing and reaches exactly one record: the
dependency tool whose container holds the grant. Held by a container of
another kind it reaches nothing. It is not `"attached"`: a container is
not attached to itself.

The shapes are tried in order, as serde tries them: a word, then the
list (the kind's own `Listed`), then the tags. The list requires its one
member and the tags refuse it, so an object is one or the other and
never both."""

WITHIN: TypeAdapter[Literal["any", "attached", "self"] | Listed | Tags] = TypeAdapter(Within)
