"""A container's declared grants, as grants of the daemon's."""

from __future__ import annotations

import importlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, cast

from pydantic import BaseModel
from pydantic_core import to_jsonable_python

from diverge_sdk.shared import permission
from diverge_sdk.shared.permission.tagging import Tagging
from diverge_sdk.shared.permission.tags import Tags
from diverge_sdk.shared.permission.within import Within

from . import grant as daemon_grant
from .providers.reach import Reach

__all__ = ["Converted", "Own", "Attached", "Tagged", "convert"]


@dataclass
class Tagged:
    """One tagging grant held within a reach no daemon grant can say:
    the tagging actions, and the tags they may touch. Whether a record is
    within the reach is the daemon's to read; whether a tag may be
    touched is `covers`."""

    actions: list[Tagging]
    """`tag`, `untag`, or both."""
    tags: Within[list[str]]
    """Which tags: `"any"`, or only these."""

    def covers(self, action: Tagging, tags: Sequence[str]) -> bool:
        """Whether the grant holds `action` and may touch every one of
        `tags`."""
        return action in self.actions and (self.tags == "any" or all(tag in self.tags for tag in tags))


@dataclass
class Own:
    """The actions a container's declaration holds within `self`, one
    list for each kind a container can be. The rules:

    1. **The container's own record.** The word reaches the one record
       the container is of.
    2. **Nothing of another kind.** The lists are kept as declared, and
       which record the container is of is the daemon's to know.
    3. **Tagging the same way**, kept with the tags it may touch: see
       `Tagged`."""

    agents: list[str] = field(default_factory=list[str])
    """Over agents."""
    standalone_tools: list[str] = field(default_factory=list[str])
    """Over standalone tools."""
    dependency_tools: list[str] = field(default_factory=list[str])
    """Over dependency tools."""
    agents_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging agents."""
    standalone_tools_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging standalone tools."""
    dependency_tools_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging dependency tools."""


@dataclass
class Attached:
    """The actions a container's declaration holds within `attached`,
    one list for each kind the word is of. The rules:

    1. **The other side of an attachment.** The word reaches the records
       attached to the container that holds the grant: a tool's attached
       agents; an agent's attached standalone tools, connected tools and
       dependency tools.
    2. **Nothing on its own side.** The lists are kept as declared, and
       what is attached is the daemon's to read.
    3. **Tagging the same way**, kept with the tags it may touch: see
       `Tagged`.
    4. **The templates of what is attached.** Over agent templates, the
       template of every agent attached to the tool, and every template
       the tool is attached to; over standalone tool templates, the
       template of every standalone tool attached to the agent."""

    agents: list[str] = field(default_factory=list[str])
    """Over agents."""
    agents_templates: list[str] = field(default_factory=list[str])
    """Over agent templates."""
    standalone_tools: list[str] = field(default_factory=list[str])
    """Over standalone tools."""
    standalone_tools_templates: list[str] = field(default_factory=list[str])
    """Over standalone tool templates."""
    connected_standalone_tools: list[str] = field(default_factory=list[str])
    """Over connected tools."""
    dependency_tools: list[str] = field(default_factory=list[str])
    """Over dependency tools."""
    agents_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging agents."""
    agents_templates_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging agent templates."""
    standalone_tools_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging standalone tools."""
    standalone_tools_templates_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging standalone tool templates."""
    connected_standalone_tools_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging connected tools."""
    dependency_tools_tagging: list[Tagged] = field(default_factory=list[Tagged])
    """Tagging dependency tools."""


@dataclass
class Converted:
    """A container's grants (a tool's or an agent's) as its program
    declared them at registration and as the daemon judges them: the
    daemon's grants, each the same actions reaching as the declared reach
    says (every one, the kind's own filter naming exactly the records
    listed, or the filter carrying the tags alone) and, apart from them,
    since no grant of the daemon's own can say it, the actions held
    within `attached` (see `Attached`) and within `self` (see `Own`).
    `never_active` is a daemon grant of its own, its filter
    `{"active":"never"}`. Nothing is widened."""

    grants: list[daemon_grant.Grant] = field(default_factory=list[daemon_grant.Grant])
    """The grants a role could hold, judged as a role's are."""
    attached: Attached = field(default_factory=Attached)
    """The actions held within `attached`, kind by kind."""
    own: Own = field(default_factory=Own)
    """The actions held within `self`, kind by kind."""


_Judged = Literal["attached", "self"] | tuple[Any]
"""Where a declared `within` goes: apart, to `attached` or to `own`;
or, in a one-tuple, the daemon's own `within`."""

_FILTERS = {
    "agents": ("diverge_sdk.daemon.endpoints.agents.list.client.request.filter", "agents"),
    "agents_templates": ("diverge_sdk.daemon.endpoints.agents.templates.list.client.request.filter", "ids"),
    "standalone_tools": ("diverge_sdk.daemon.endpoints.standalone_tools.list.client.request.filter", "tools"),
    "standalone_tools_templates": ("diverge_sdk.daemon.endpoints.standalone_tools.templates.list.client.request.filter", "ids"),
    "connected_standalone_tools": ("diverge_sdk.daemon.endpoints.connected_standalone_tools.list.client.request.filter", "tools"),
    "dependency_tools": ("diverge_sdk.daemon.endpoints.dependency_tools.list.client.request.filter", "tools"),
    "accounts": ("diverge_sdk.daemon.endpoints.accounts.list.client.request.filter", "identities"),
    "roles": ("diverge_sdk.daemon.endpoints.roles.list.client.request.filter", "names"),
    "daemons": ("diverge_sdk.daemon.endpoints.daemons.list.client.request.filter", "ids"),
    "identities": ("diverge_sdk.daemon.endpoints.identities.list.client.request.filter", "identities"),
    "volumes": ("diverge_sdk.daemon.endpoints.volumes.list.client.request.filter", "volumes"),
    "postgres_compartments": ("diverge_sdk.daemon.endpoints.postgres.compartments.list.client.request.filter", "compartments"),
}
"""Each kind's daemon list filter, by module, and the member its list
names records by. The grants over providers, through them and over
images reach by `providers.Reach` instead, by `identities`."""

_REACHED = {"providers", "providers_daemons", "images"}


def _filter(kind: str) -> type[BaseModel]:
    """The kind's daemon `Filter`, or `providers.Reach`."""
    if kind in _REACHED:
        return Reach
    module, _ = _FILTERS[kind]
    made: type[BaseModel] = importlib.import_module(module).Filter
    return made


def _within(kind: str, declared: Any) -> Any:
    """A declared reach as the daemon's `within`: `"any"` as it is, a
    list as the filter naming exactly those records, tags as the filter
    carrying them alone, and `never_active` as `{"active":"never"}`. The
    two filters are never one: a reach is a list or tags and not both, so
    no filter made here names records and tags together."""
    if declared == "any":
        return "any"
    made = _filter(kind)
    if declared == "never_active":
        return made.model_validate({"active": "never"})
    if isinstance(declared, Tags):
        members: dict[str, Any] = {}
        if declared.all_tags:
            members["all_tags"] = list(declared.all_tags)
        if declared.any_tags:
            members["any_tags"] = list(declared.any_tags)
        return made.model_validate(members)
    member = "identities" if kind in _REACHED else _FILTERS[kind][1]
    listed = to_jsonable_python(getattr(declared, member), by_alias=True)
    return made.model_validate({member: listed})


def _judge(kind: str, declared: Any) -> _Judged:
    """Where a declared `within` of `kind` goes."""
    if declared in ("attached", "self"):
        return "attached" if declared == "attached" else "self"
    return (_within(kind, declared),)


def _shaped(kind: str, declared: Any, attached: tuple[list[Any], list[Tagged]] | None, own: tuple[list[Any], list[Tagged]] | None) -> Any:
    """The daemon's permission a declared one is, or `None` where its
    actions went apart, to `attached` or to `own`."""
    if isinstance(declared, list):
        return list(cast("list[Any]", declared))
    daemon_kind = importlib.import_module(f"diverge_sdk.daemon.grant.{kind}")
    judged = _judge(kind, declared.within)
    tags: Within[list[str]] | None = getattr(declared, "tags", None)
    if judged == "attached" or judged == "self":
        sink = attached if judged == "attached" else own
        if sink is not None:
            if tags is not None:
                sink[1].append(Tagged(actions=list(declared.actions), tags=tags))
            else:
                sink[0].extend(declared.actions)
        return None
    if tags is not None:
        return daemon_kind.TagsVariant(actions=list(declared.actions), within=judged[0], tags=tags)
    return daemon_kind.OverVariant(actions=list(declared.actions), within=judged[0])


def _daemon_grant(declared: permission.Grant, attached: Attached, own: Own) -> daemon_grant.Grant | None:
    """The daemon's grant a shared grant is, or `None` for a grant
    within `attached` or within `self`, its actions added to `attached`
    or to `own` to be judged apart."""
    kind = next(iter(type(declared).model_fields))
    value: Any = getattr(declared, kind)
    if kind in ("postgres", "events"):
        made: Any = value
    else:
        sinks: dict[str, tuple[tuple[list[Any], list[Tagged]] | None, tuple[list[Any], list[Tagged]] | None]] = {
            "agents": ((attached.agents, attached.agents_tagging), (own.agents, own.agents_tagging)),
            "agents_templates": ((attached.agents_templates, attached.agents_templates_tagging), None),
            "standalone_tools": (
                (attached.standalone_tools, attached.standalone_tools_tagging),
                (own.standalone_tools, own.standalone_tools_tagging),
            ),
            "standalone_tools_templates": ((attached.standalone_tools_templates, attached.standalone_tools_templates_tagging), None),
            "connected_standalone_tools": ((attached.connected_standalone_tools, attached.connected_standalone_tools_tagging), None),
            "dependency_tools": (
                (attached.dependency_tools, attached.dependency_tools_tagging),
                (own.dependency_tools, own.dependency_tools_tagging),
            ),
        }
        into_attached, into_own = sinks.get(kind, (None, None))
        made = _shaped(kind, value, into_attached, into_own)
        if made is None:
            return None
    wrapper: Callable[..., daemon_grant.Grant] = getattr(daemon_grant, "".join(part.title() for part in kind.split("_")))
    return wrapper(**{kind: made})


def convert(grants: Sequence[permission.Grant]) -> Converted:
    """A container's declared grants as the daemon judges them: the
    Rust's `From<Vec<shared::permission::Grant>> for Converted`."""
    converted = Converted()
    for declared in grants:
        made = _daemon_grant(declared, converted.attached, converted.own)
        if made is not None:
            converted.grants.append(made)
    return converted
