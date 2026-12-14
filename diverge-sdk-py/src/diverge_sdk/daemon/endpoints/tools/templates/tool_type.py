"""What a tool template says of itself beside what every template
says: that it is one."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from diverge_sdk._model import Model, is_empty
from diverge_sdk.daemon import template
from diverge_sdk.daemon.expose.expose import Expose

__all__ = ["ToolType", "Template", "Shown"]


class ToolType(Model):
    """`"type":"tool"`, and what only a tool template has beside it: what
    tells a tool template from an agent template with the same image,
    limits and arguments. Flat among the template's members: a template
    whose `type` is anything else does not decode as a tool template.
    How every tool made from the template is kept running is not here:
    it is the image's own to say, the `mode` of its document
    (`shared.containers.info.Tool`)."""

    type: Literal["tool"] = "tool"
    """The one word, `"tool"`."""
    expose: list[Expose] = Field(default_factory=list[Expose], exclude_if=is_empty)
    """What of every tool made from the template is reached at a public
    URL: see `daemon.expose`. A tool template's alone: an agent has
    neither door, and an agent template has no such member. Inside the
    hash; absent from the JSON when empty, so a template that exposes
    nothing hashes as it did before this member was."""


Template = template.Template[ToolType]
"""A tool template: the daemon's one `daemon.template.Template`, typed
`ToolType`."""

Shown = template.Shown[ToolType]
"""A tool template as a get or a list answers it: the daemon's one
`daemon.template.Shown`, typed `ToolType`."""
