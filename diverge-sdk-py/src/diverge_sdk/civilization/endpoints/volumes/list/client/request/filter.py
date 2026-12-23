"""What narrows a list of volumes."""

from __future__ import annotations


from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk.civilization.agent_log.identity import Identity
from diverge_sdk.provider.endpoints.volumes.mode import Mode
from diverge_sdk.shared.permission.volumes.key import Key
from diverge_sdk.shared.permission.within import mixed

__all__ = ["Filter"]


class Filter(Model):
    """The filter over volumes: every member optional, and every one given a
    condition a volume passes or does not. In a list request it is
    flattened into the request and narrows what the civilization sends. A filter
    with no member given passes every volume.

    # Any one of, every one of

    A member that lists candidates matches a volume that is any one of
    them, or is held by any one of them. An empty list is absent, and
    matches every volume."""

    volumes: list[Key] = Field(default_factory=list[Key], exclude_if=is_empty)
    """Exactly these volumes, each by the provider that holds it and its name
    there, together. See `Key`. Absent when empty, and then any volume."""
    providers: list[Identity] = Field(default_factory=list[Identity], exclude_if=is_empty)
    """Held by any one of these providers: see `Identity`."""
    names: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Any one of these names, on whichever provider."""
    modes: list[Mode] = Field(default_factory=list[Mode], exclude_if=is_empty)
    """In any one of these modes: see `Mode`."""
    mounted: bool | None = Field(default=None, exclude_if=is_none)
    """Whether some agent or tool of the civilization's names it in its mounts —
    what a `delete` answers `InUse` for — `true`, or none, `false`;
    absent, either."""
    all_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Every one of these among the volume's tags, as `tag` put them. Absent
    when empty, and then any tags."""
    any_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Any one of these among the volume's tags, as `tag` put them; with
    `all_tags`, both hold. Absent when empty, and then any tags."""
    created_from: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The earliest `created` to list, inclusive; absent, no earliest."""
    created_to: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The latest `created` to list, inclusive; absent, no latest."""

    def mixed(self) -> str | None:
        """As a grant's `within`: `volumes` and `names` name records, and
        `all_tags` and `any_tags` are the tags. Every other member
        narrows. See `shared.permission.Only`."""
        return mixed([bool(self.volumes), bool(self.names)], bool(self.all_tags) or bool(self.any_tags))
