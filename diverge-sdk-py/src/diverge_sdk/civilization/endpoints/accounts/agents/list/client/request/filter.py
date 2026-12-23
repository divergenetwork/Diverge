"""What narrows a list of the agents accounts hold."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk.shared.identity import Identity

__all__ = ["Filter"]


class Filter(Model):
    """The filter over the agents accounts hold: every member optional,
    and every one given a condition an agent passes or does not. In a
    list request it is flattened into the request and narrows what the
    civilization sends. A filter with no member given passes every agent.

    # Any one of, every one of

    A member that lists candidates matches an agent that is any one of
    them, or has any one of them; `all_tags` an agent that carries every
    one of them, `any_tags` one that carries any one of them. An empty
    list is absent, and matches every agent."""

    identities: list[Identity] = Field(default_factory=list[Identity], exclude_if=is_empty)
    """Held by any one of these accounts, by identity."""
    civilizations: list[Identity] = Field(default_factory=list[Identity], exclude_if=is_empty)
    """Of any one of these civilizations, by the identity of the civilization the agent
    is of: its `civilization_issuer` and `civilization_subject`."""
    templates: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Made from any one of these templates on its civilization, by id."""
    tools: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """With any one of these tools attached, by tool template id."""
    all_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Every one of these among the agent's tags, as `tag`
    (`civilization.endpoints.accounts.agents.tag`) put them. Absent when empty,
    and then any tags."""
    any_tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Any one of these among the agent's tags; with `all_tags`, both
    hold. Absent when empty, and then any tags."""
    created_from: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The earliest `created` to list, inclusive; absent, no earliest."""
    created_to: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """The latest `created` to list, inclusive; absent, no latest."""
