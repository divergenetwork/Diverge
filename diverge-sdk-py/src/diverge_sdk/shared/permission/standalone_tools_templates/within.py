"""Every standalone tool template, the templates of the standalone tools attached to the agent that asks, the templates listed, or only these."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk.shared.permission.tags import Tags

from .listed import Listed

__all__ = ["Within", "WITHIN"]

Within = Annotated[Literal["any", "attached"] | Listed | Tags, Field(union_mode="left_to_right")]
"""How far a grant over standalone tool templates reaches. Flat on the
wire: the string `"any"`, every one; the string `"attached"`; the object
`{"ids":[...]}`, exactly the templates listed; or the tags object as it
is, a test. A string that is neither word does not decode.

`"attached"` names nothing and reaches the templates of the standalone
tools attached to the agent that asks: held by an agent, the template of
every standalone tool attached to it or to its template; held by a tool,
nothing. A connected tool's template and a dependency tool's are not
reached. Every action and tagging may be held within it. There is no
`self` over templates: a container's own template is not attached to it.

The shapes are tried in order, as serde tries them: a word, then the
list (the kind's own `Listed`), then the tags. The list requires its one
member and the tags refuse it, so an object is one or the other and
never both."""

WITHIN: TypeAdapter[Literal["any", "attached"] | Listed | Tags] = TypeAdapter(Within)
