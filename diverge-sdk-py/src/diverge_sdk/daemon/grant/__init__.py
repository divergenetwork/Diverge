"""Grants: what a role allows, kind by kind.

A GRANT is one permission over one kind of thing the daemon holds
(agents, agent templates, standalone tools, their templates, connected
tools, dependency tools, providers, daemons, accounts, roles, volumes,
the database, the events, images, the host's identities) and a role is a
list of them, held by accounts. On the wire a grant is one object with
one member, named for the kind, whose value is the kind's permission:
`{"agents":...}`, `{"providers":...}`. Every kind's permission takes one
of these shapes, and the shape is the logic:

- **To make.** A bare array of the kind's making actions,
  `{"agents":["create"]}`. Holding the action is the whole of it.
- **Over what exists.** An object of `actions` and `within`, how far
  they reach: `"any"`, or the kind's own list filter read as a TEST. A
  `within` reaches all, exactly the records it names, or by tags, and
  never two of them: a filter that names records and tags together, or
  names records by two members, does not validate (see
  `shared.permission.Only`). "These records, or anything tagged so" is
  two grants: grants only add.
- **Tagging.** An object of `actions` (`tag`, `untag` or both),
  `within` as above, and `tags`: `"any"`, or the list of them.
- **Over the one thing.** For the database and the events, a bare array
  of the kind's actions: there is nothing to name and nothing to narrow.

Each shape is its own variant, and an object that is none of them does
not validate.

# How a request is judged

The daemon collects every grant of the request's action from every role
the account holds, and the request is allowed when any one of them
allows it. No grant denies, so the union is the whole rule. An action no
grant allows is refused, and the refusal is the endpoint's `forbidden`.
A list is judged thing by thing. Two actions name no endpoint of their
own kind: `assign` over accounts and `grant` over roles. Moving files is
two-sided (`download`/`transfer` over the source, `upload` over the
destination), and so is mounting (`mount` over the volume beside the
container's `create` or `edit`).

# The actions are the shared ones

Every kind's `Make` and `Over`, with `Tagging` and `Within`, are defined
once in `shared.permission` and re-exported here. A grant a container's
program declares becomes one of these by `convert`: the same actions,
reaching by a filter that names the records it listed, or one of its
tags alone. The providers' grants reach by a test of their own,
`providers.Reach`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.permission.tagging import Tagging as Tagging
from diverge_sdk.shared.permission.within import Within as Within

from .grant import *  # noqa: F403
from .convert import *  # noqa: F403

from diverge_sdk.shared.permission import events as events, postgres as postgres

if TYPE_CHECKING:
    from . import (
        accounts as accounts,
        agents as agents,
        agents_templates as agents_templates,
        connected_standalone_tools as connected_standalone_tools,
        daemons as daemons,
        dependency_tools as dependency_tools,
        identities as identities,
        images as images,
        postgres_compartments as postgres_compartments,
        providers as providers,
        providers_daemons as providers_daemons,
        roles as roles,
        standalone_tools as standalone_tools,
        standalone_tools_templates as standalone_tools_templates,
        volumes as volumes,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(
        __name__,
        (
            "accounts",
            "agents",
            "agents_templates",
            "connected_standalone_tools",
            "daemons",
            "dependency_tools",
            "identities",
            "images",
            "postgres_compartments",
            "providers",
            "providers_daemons",
            "roles",
            "standalone_tools",
            "standalone_tools_templates",
            "volumes",
        ),
    )
