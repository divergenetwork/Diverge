"""What narrows a list of connected tools."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.daemon._time import UtcDateTime
from diverge_sdk.daemon.creator import Creator
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.shared.permission.connected_standalone_tools.key import Key
from diverge_sdk.shared.permission.within import mixed

__all__ = ["Filter"]


class Filter(Model):
    """The filter over connected tools: every member optional, and every
    one given a condition a tool passes or does not. In a list request it
    is flattened into the request and narrows what the daemon sends; in a
    grant's `within` it is read as a test (`tools` and `names` name
    records, `all_tags` and `any_tags` are the tags, every other member
    narrows). A filter with no member given passes every tool.

    A member that lists candidates matches a tool that is any one of them,
    is on any one of them, or was made by any one of them; `all_tags` a
    tool that carries every one of them, `any_tags` one that carries any
    one of them. An empty list is absent, and matches every tool."""

    tools: list[Key] = Field(default_factory=list[Key], exclude_if=is_empty)
    """Exactly these tools, each by what names it once and for all: the
    daemon it is on, the tool there, and its index. See
    `shared.permission.connected_standalone_tools.Key`. Absent when empty,
    and then any tool."""
    names: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Any one of these names, as a create gave them."""
    daemons: list[DaemonId] = Field(default_factory=list[DaemonId], exclude_if=is_empty)
    """On any one of these daemons, by the ID of this daemon's record of
    each, as the create named it: the tool's `daemon`, the first of its
    route's daemons where it has a route. Empty, any."""
    creators: list[Creator] = Field(default_factory=list[Creator], exclude_if=is_empty)
    """Made by any one of these, directly: see `daemon.creator.Creator`.
    Absent when empty, and then made by anybody."""
    active: bool | None = Field(default=None, exclude_if=is_none)
    """Whether active (a call or a read the daemon routed into it in
    flight), `True`, or not, `False`; absent, either."""
    deployed: bool | None = Field(default=None, exclude_if=is_none)
    """Whether deployed (its connect held), `True`, or not, `False`;
    absent, either."""
    attached_agent_instances: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Attached directly to every one of these agents, by name. Absent
    when empty, and then any attachments."""
    attached_agent_templates: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Attached to every one of these agent templates, by id. Absent when
    empty, and then any attachments."""
    all_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Every one of these among the tool's tags, as `tag` put them. Absent
    when empty, and then any tags."""
    any_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Any one of these among the tool's tags; with `all_tags`, both hold.
    Absent when empty, and then any tags."""
    created_from: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The earliest `created` to list, inclusive; absent, no earliest."""
    created_to: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The latest `created` to list, inclusive; absent, no latest."""

    def mixed(self) -> str | None:
        """As a grant's `within`: `tools` and `names` name records, and
        `all_tags` and `any_tags` are the tags. Every other member
        narrows. See `shared.permission.Only`."""
        return mixed([bool(self.tools), bool(self.names)], bool(self.all_tags) or bool(self.any_tags))
