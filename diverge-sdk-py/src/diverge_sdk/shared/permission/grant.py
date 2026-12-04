"""One grant, by the kind it is over."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from . import (
    accounts,
    agents,
    agents_templates,
    connected_standalone_tools,
    daemons,
    dependency_tools,
    events,
    identities,
    images,
    postgres,
    postgres_compartments,
    providers,
    providers_daemons,
    roles,
    standalone_tools,
    standalone_tools_templates,
    volumes,
)

__all__ = [
    "Grant",
    "GRANT",
    "Agents",
    "AgentsTemplates",
    "StandaloneTools",
    "StandaloneToolsTemplates",
    "ConnectedStandaloneTools",
    "DependencyTools",
    "Providers",
    "ProvidersDaemons",
    "Daemons",
    "Accounts",
    "Roles",
    "Volumes",
    "Postgres",
    "PostgresCompartments",
    "Events",
    "Images",
    "Identities",
]

_agents = agents.Permission
_agents_templates = agents_templates.Permission
_standalone_tools = standalone_tools.Permission
_standalone_tools_templates = standalone_tools_templates.Permission
_connected_standalone_tools = connected_standalone_tools.Permission
_dependency_tools = dependency_tools.Permission
_providers = providers.Permission
_providers_daemons = providers_daemons.Permission
_daemons = daemons.Permission
_accounts = accounts.Permission
_roles = roles.Permission
_volumes = volumes.Permission
_postgres = postgres.Permission
_postgres_compartments = postgres_compartments.Permission
_events = events.Permission
_images = images.Permission
_identities = identities.Permission


class Agents(Strict):
    """Over agents: see `agents.Permission`."""

    agents: _agents


class AgentsTemplates(Strict):
    """Over agent templates: see `agents_templates.Permission`."""

    agents_templates: _agents_templates


class StandaloneTools(Strict):
    """Over standalone tools: see `standalone_tools.Permission`."""

    standalone_tools: _standalone_tools


class StandaloneToolsTemplates(Strict):
    """Over standalone tool templates: see
    `standalone_tools_templates.Permission`."""

    standalone_tools_templates: _standalone_tools_templates


class ConnectedStandaloneTools(Strict):
    """Over connected tools, other daemons' standalone tools held here:
    see `connected_standalone_tools.Permission`."""

    connected_standalone_tools: _connected_standalone_tools


class DependencyTools(Strict):
    """Over dependency tools: see `dependency_tools.Permission`."""

    dependency_tools: _dependency_tools


class Providers(Strict):
    """Over the daemon's providers: see `providers.Permission`."""

    providers: _providers


class ProvidersDaemons(Strict):
    """Through the daemon's providers, over the daemons connected to
    them: see `providers_daemons.Permission`."""

    providers_daemons: _providers_daemons


class Daemons(Strict):
    """Over the remote daemons it reaches: see `daemons.Permission`."""

    daemons: _daemons


class Accounts(Strict):
    """Over accounts: see `accounts.Permission`."""

    accounts: _accounts


class Roles(Strict):
    """Over roles: see `roles.Permission`."""

    roles: _roles


class Volumes(Strict):
    """Over volumes: see `volumes.Permission`."""

    volumes: _volumes


class Postgres(Strict):
    """Over the database: see `postgres.Permission`."""

    postgres: _postgres


class PostgresCompartments(Strict):
    """Over the database's compartments: see
    `postgres_compartments.Permission`."""

    postgres_compartments: _postgres_compartments


class Events(Strict):
    """Over the events: see `events.Permission`."""

    events: _events


class Images(Strict):
    """Over images: see `images.Permission`."""

    images: _images


class Identities(Strict):
    """Over the host's identities: see `identities.Permission`."""

    identities: _identities


Grant = (
    Agents
    | AgentsTemplates
    | StandaloneTools
    | StandaloneToolsTemplates
    | ConnectedStandaloneTools
    | DependencyTools
    | Providers
    | ProvidersDaemons
    | Daemons
    | Accounts
    | Roles
    | Volumes
    | Postgres
    | PostgresCompartments
    | Events
    | Images
    | Identities
)
"""One grant: a permission over one kind of thing the daemon holds,
reaching all, the records it lists, or by tags (or, over agents and the
tool kinds, by the words their `Within` adds). Externally tagged by the
kind's name: one object with one member, `{"agents":...}`,
`{"volumes":...}`, whose value is that kind's `Permission`. Snake case
on the wire: `"agents"`, `"agents_templates"`, `"standalone_tools"`,
`"standalone_tools_templates"`, `"connected_standalone_tools"`,
`"dependency_tools"`, `"providers"`, `"providers_daemons"`, `"daemons"`,
`"accounts"`, `"roles"`, `"volumes"`, `"postgres"`,
`"postgres_compartments"`, `"events"`, `"images"`, `"identities"`: the
kinds of the daemon's `Grant`, which is made of these."""

GRANT: TypeAdapter[Grant] = TypeAdapter(Grant)
