"""Every agent, the agents attached to the tool that asks, those never active, the agents listed, or only these."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk.shared.permission.tags import Tags

from .listed import Listed

__all__ = ["Within", "WITHIN"]

Within = Annotated[Literal["any", "attached", "self", "never_active"] | Listed | Tags, Field(union_mode="left_to_right")]
"""How far a grant over agents reaches: every agent there is, the agents
attached to the tool holding the grant, the agents that have never been
active, the agents listed, or only those the `Tags` let through. Flat on
the wire: the string `"any"`, the string `"attached"`, the string
`"never_active"`, the object `{"agents":[...]}`, or the tags object as
it is. `"attached"` names nothing and reaches the records on the other
side of an attachment from the container that holds the grant: held by
an agent's container it reaches nothing, since no agent is attached to
an agent, and the three tool kinds have the same word the other way (see
`standalone_tools.Within`). It reaches, for a standalone tool, the
agents it is attached to directly and every agent of every template it
is attached to; for a dependency tool, the agents attached to it - for a
tool of the `instance` scope the one agent it was deployed for.
`"never_active"` reaches every agent no container has ever been started
for, judged at each request, so an agent leaves it the moment it first
runs. `{"agents":[...]}` reaches exactly the agents listed, each by its
template and index, and no other: what a program whose arguments are a
list of agents declares, from those arguments, at each registration. An
empty list reaches nothing. `"self"` names nothing and reaches exactly
one record: the agent whose container holds the grant. Held by a
container of another kind it reaches nothing. It is not `"attached"`: a
container is not attached to itself.

The shapes are tried in order, as serde tries them: a word, then the
list (the kind's own `Listed`), then the tags. The list requires its one
member and the tags refuse it, so an object is one or the other and
never both."""

WITHIN: TypeAdapter[Literal["any", "attached", "self", "never_active"] | Listed | Tags] = TypeAdapter(Within)
