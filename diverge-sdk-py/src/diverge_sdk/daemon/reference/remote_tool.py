"""A standalone tool on another daemon, named once and for all."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict

from .tool import ToolTemplateIndex

__all__ = ["RemoteTool"]


class RemoteTool(Strict):
    """The standalone tool another daemon holds, which a connected tool
    is held from: by its template and its index there, and no other way.
    The rules:

    1. **Never by its name.** A name names a tool for now; what a
       connected tool is held from is stated once and for all, so that
       the three that name the connected tool (its daemon, this, and its
       index) never come to name another, and a `link` can always be
       written to it.
    2. **One JSON object**, `{"template":...,"index":...}`: the form of
       `Tool`'s once-and-for-all variant, member for member. An object
       with any other member, `name` among them, does not validate.
    3. **The other daemon reads it as a `Tool`**: the connect this daemon
       opens there names the tool by that pair, as `tool()` makes it."""

    template: str
    """The template the tool was made from on its daemon, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The tool's number among all tools that daemon ever made from that
    template, as its list item there carries it."""

    def tool(self) -> ToolTemplateIndex:
        """The `Tool` the other daemon reads this as: the Rust's
        `From<RemoteTool> for Tool`."""
        return ToolTemplateIndex(template=self.template, index=self.index)
