"""The tool on the other side."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model
from diverge_sdk.civilization.key.owner import Owner
from diverge_sdk.shared.containers.request.image import Image

__all__ = ["Tool", "TOOL", "image"]


class Tool(Model):
    """A tool, as the civilization attests it on the `_meta` of what its
    server answers: the result of a tool call and of a resource read,
    each tool of a tools list, each resource of a resources list, each
    notification. One object, its `kind` the string `tool`:
    `{"kind":"tool","image":...,"template":...,"owner":...}`.

    A tool is its template and its owner, and the image its container
    was made from. The rules:

    1. **A tool this civilization runs**: the image and the template are the
       run request's, and the owner the agent the tool is for, or nobody
       in particular: see `civilization.key.Owner`.
    2. **A tool another civilization runs**, which an agent here lists: the
       owner is that civilization, as the agent's record names it, and the
       image and the template are what that civilization told in the
       `Connected` answer that opened the `tools.connect`, once, as the
       scope opened: this civilization's stamp, not that civilization's, which is
       replaced."""

    kind: Literal["tool"] = "tool"
    image: Image
    """The image it was made from."""
    template: str
    """The tool template it was made from, by id."""
    owner: Owner
    """Whose it is: see `civilization.key.Owner`."""


TOOL: TypeAdapter[Tool] = TypeAdapter(Tool)


def image(tool: Tool) -> Image:
    """The image the tool's container was made from."""
    return tool.image
