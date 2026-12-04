// A container's declared grants, as grants of the daemon's.

import * as permission from "../../shared/permission/index.js";
import type { Tagging, Tags, Within } from "../../shared/permission/index.js";
import type { Filter as AccountsFilter } from "../endpoints/accounts/list/client/request/filter.js";
import type { Filter as AgentsFilter } from "../endpoints/agents/list/client/request/filter.js";
import type { Filter as AgentsTemplatesFilter } from "../endpoints/agents/templates/list/client/request/filter.js";
import type { Filter as ConnectedStandaloneToolsFilter } from "../endpoints/connected_standalone_tools/list/client/request/filter.js";
import type { Filter as DaemonsFilter } from "../endpoints/daemons/list/client/request/filter.js";
import type { Filter as DependencyToolsFilter } from "../endpoints/dependency_tools/list/client/request/filter.js";
import type { Filter as IdentitiesFilter } from "../endpoints/identities/list/client/request/filter.js";
import type { Filter as PostgresCompartmentsFilter } from "../endpoints/postgres/compartments/list/client/request/filter.js";
import type { Filter as RolesFilter } from "../endpoints/roles/list/client/request/filter.js";
import type { Filter as StandaloneToolsFilter } from "../endpoints/standalone_tools/list/client/request/filter.js";
import type { Filter as StandaloneToolsTemplatesFilter } from "../endpoints/standalone_tools/templates/list/client/request/filter.js";
import type { Filter as VolumesFilter } from "../endpoints/volumes/list/client/request/filter.js";
import type { Grant } from "./grant.js";
import type * as accounts from "./accounts/index.js";
import type * as agents from "./agents/index.js";
import type * as agents_templates from "./agents_templates/index.js";
import type * as connected_standalone_tools from "./connected_standalone_tools/index.js";
import type * as daemons from "./daemons/index.js";
import type * as dependency_tools from "./dependency_tools/index.js";
import type * as identities from "./identities/index.js";
import type * as postgres_compartments from "./postgres_compartments/index.js";
import type * as providers from "./providers/index.js";
import type * as roles from "./roles/index.js";
import type * as standalone_tools from "./standalone_tools/index.js";
import type * as standalone_tools_templates from "./standalone_tools_templates/index.js";
import type * as volumes from "./volumes/index.js";
import type { Reach as ProvidersReach } from "./providers/reach.js";

/**
 * One tagging grant held within a reach no daemon grant can say: the
 * tagging actions, and the tags they may touch. Whether a record is
 * within the reach is the daemon's to read; whether a tag may be
 * touched is `covers`.
 */
export interface Tagged {
  /** `tag`, `untag`, or both. */
  actions: Tagging[];
  /** Which tags: `"any"`, or only these. */
  tags: Within<string[]>;
}

/** Whether `tagged` holds `action` and may touch every one of `tags`. */
export function covers(tagged: Tagged, action: Tagging, tags: readonly string[]): boolean {
  return tagged.actions.includes(action) && (tagged.tags === "any" || tags.every((tag) => (tagged.tags as string[]).includes(tag)));
}

/**
 * The actions a container's declaration holds within `self`, one list
 * for each kind a container can be. The rules:
 *
 * 1. **The container's own record.** The word reaches the one record
 *    the container is of: an agent's container its agent, a
 *    standalone tool's its tool, a dependency tool's its tool.
 * 2. **Nothing of another kind.** An agent that declares `self` over
 *    a tool kind, and a tool that declares it over agents or over the
 *    other tool kind, holds actions that reach nothing: the lists are
 *    kept as declared, and which record the container is of is the
 *    daemon's to know.
 * 3. **Tagging the same way**, kept with the tags it may touch: see
 *    `Tagged`.
 */
export interface Own {
  /** Over agents. */
  agents: permission.agents.Over[];
  /** Over standalone tools. */
  standalone_tools: permission.standalone_tools.Over[];
  /** Over dependency tools. */
  dependency_tools: permission.dependency_tools.Over[];
  /** Tagging agents. */
  agents_tagging: Tagged[];
  /** Tagging standalone tools. */
  standalone_tools_tagging: Tagged[];
  /** Tagging dependency tools. */
  dependency_tools_tagging: Tagged[];
}

/**
 * The actions a container's declaration holds within `attached`, one
 * list for each kind the word is of. The rules:
 *
 * 1. **The other side of an attachment.** The word reaches the
 *    records attached to the container that holds the grant: a
 *    tool's attached agents; an agent's attached standalone tools,
 *    connected tools and dependency tools.
 * 2. **The templates of what is attached.** Over agent templates,
 *    the word reaches the template of every agent attached to the
 *    tool, and every template the tool is attached to; over
 *    standalone tool templates, the template of every standalone
 *    tool attached to the agent. On its own side it reaches nothing,
 *    as rule 3 states.
 * 3. **Nothing on its own side.** A tool that declares `attached`
 *    over a tool kind, and an agent that declares it over agents,
 *    holds actions that reach nothing: the lists are kept as
 *    declared, and what is attached is the daemon's to read.
 * 4. **Tagging the same way.** A tagging grant within `attached`
 *    reaches what an ordinary one does, and is kept with the tags it
 *    may touch: see `Tagged`.
 */
export interface Attached {
  /** Over agents. */
  agents: permission.agents.Over[];
  /** Over agent templates. */
  agents_templates: permission.agents_templates.Over[];
  /** Over standalone tools. */
  standalone_tools: permission.standalone_tools.Over[];
  /** Over standalone tool templates. */
  standalone_tools_templates: permission.standalone_tools_templates.Over[];
  /** Over connected tools. */
  connected_standalone_tools: permission.connected_standalone_tools.Over[];
  /** Over dependency tools. */
  dependency_tools: permission.dependency_tools.Over[];
  /** Tagging agents. */
  agents_tagging: Tagged[];
  /** Tagging agent templates. */
  agents_templates_tagging: Tagged[];
  /** Tagging standalone tools. */
  standalone_tools_tagging: Tagged[];
  /** Tagging standalone tool templates. */
  standalone_tools_templates_tagging: Tagged[];
  /** Tagging connected tools. */
  connected_standalone_tools_tagging: Tagged[];
  /** Tagging dependency tools. */
  dependency_tools_tagging: Tagged[];
}

/**
 * A container's grants — a tool's or an agent's — as its program
 * declared them at registration and as the daemon judges them: the
 * daemon's grants, each the same actions reaching as the declared
 * reach says — every one, the kind's own filter naming exactly the
 * records listed, or the filter carrying the tags alone — and, apart
 * from them, since no grant of the daemon's own can say it, the
 * actions held within `attached`, kind by kind, ordinary and tagging,
 * which the daemon judges by what is attached to the container: see
 * `Attached`; and the actions held within `self`, which it judges by
 * which record the container is of: see `Own`. `never_active` is a
 * daemon grant of its own, its filter `{"active": "never"}`. Nothing
 * is widened: a filter naming records reaches those records and
 * nothing else, a filter of tags alone what the tags test reaches and
 * nothing else, `attached` what is attached to the container and
 * nothing else, and `never_active` the agents that have never run and
 * nothing else.
 */
export interface Converted {
  /** The grants a role could hold, judged as a role's are. */
  grants: Grant[];
  /** The actions held within `attached`, kind by kind. */
  attached: Attached;
  /** The actions held within `self`, kind by kind. */
  own: Own;
}

/** A container's declared grants, converted: the Rust's `From<Vec<permission::Grant>> for Converted`. */
export function convert(grants: readonly permission.Grant[]): Converted {
  const converted: Converted = {
    grants: [],
    attached: {
      agents: [],
      agents_templates: [],
      standalone_tools: [],
      standalone_tools_templates: [],
      connected_standalone_tools: [],
      dependency_tools: [],
      agents_tagging: [],
      agents_templates_tagging: [],
      standalone_tools_tagging: [],
      standalone_tools_templates_tagging: [],
      connected_standalone_tools_tagging: [],
      dependency_tools_tagging: [],
    },
    own: {
      agents: [],
      standalone_tools: [],
      dependency_tools: [],
      agents_tagging: [],
      standalone_tools_tagging: [],
      dependency_tools_tagging: [],
    },
  };
  for (const grant of grants) {
    const daemon = daemonGrant(grant, converted.attached, converted.own);
    if (daemon !== null) {
      converted.grants.push(daemon);
    }
  }
  return converted;
}

/** Where a declared `within` lands: a daemon `within`, or one of the two words no daemon grant can say. */
type Judged<F> = { readonly within: Within<F> } | "attached" | "self";

/** Where a word's actions go, for a kind that has it; absent, the kind has no such word. */
interface Sinks<O> {
  readonly attached?: { readonly over: O[]; readonly tagging: Tagged[] };
  readonly own?: { readonly over: O[]; readonly tagging: Tagged[] };
}

/**
 * One permission of the three shapes — to make, over, tagging — with
 * its `within` judged: the daemon's permission, or `null` where the
 * actions went to `attached` or `own`.
 */
function shaped<M, O, W, F>(
  declared: readonly M[] | { actions: O[]; within: W } | { actions: Tagging[]; within: W; tags: Within<string[]> },
  judge: (within: W) => Judged<F>,
  sinks: Sinks<O>,
): unknown {
  // Built by construction: the declared shape, its `within` the daemon's.
  if (Array.isArray(declared)) {
    return [...(declared as readonly M[])];
  }
  const object = declared as { actions: O[]; within: W } | { actions: Tagging[]; within: W; tags: Within<string[]> };
  const judged = judge(object.within);
  if ("tags" in object) {
    const { actions, tags } = object;
    if (judged === "attached" || judged === "self") {
      const sink = judged === "attached" ? sinks.attached : sinks.own;
      sink?.tagging.push({ actions, tags });
      return null;
    }
    return { actions, within: judged.within, tags };
  }
  if (judged === "attached" || judged === "self") {
    const sink = judged === "attached" ? sinks.attached : sinks.own;
    sink?.over.push(...object.actions);
    return null;
  }
  return { actions: object.actions, within: judged.within };
}

/**
 * The daemon's grant a shared grant is, or — for a grant within
 * `attached` or within `self`, which no daemon grant can say — `null`,
 * the actions it holds added to `attached` or to `own` to be judged
 * apart.
 */
function daemonGrant(grant: permission.Grant, attached: Attached, own: Own): Grant | null {
  if ("agents" in grant) {
    const p = shaped(grant.agents, agentsJudged, {
      attached: { over: attached.agents, tagging: attached.agents_tagging },
      own: { over: own.agents, tagging: own.agents_tagging },
    });
    return p === null ? null : { agents: p as agents.Permission };
  }
  if ("agents_templates" in grant) {
    const p = shaped(grant.agents_templates, (within: permission.agents_templates.Within) => (within === "attached" ? within : { within: agentsTemplatesWithin(within) }), {
      attached: { over: attached.agents_templates, tagging: attached.agents_templates_tagging },
    });
    return p === null ? null : { agents_templates: p as agents_templates.Permission };
  }
  if ("standalone_tools" in grant) {
    const p = shaped(
      grant.standalone_tools,
      (within: permission.standalone_tools.Within) =>
        within === "attached" || within === "self" ? within : { within: standaloneToolsWithin(within) },
      {
        attached: { over: attached.standalone_tools, tagging: attached.standalone_tools_tagging },
        own: { over: own.standalone_tools, tagging: own.standalone_tools_tagging },
      },
    );
    return p === null ? null : { standalone_tools: p as standalone_tools.Permission };
  }
  if ("standalone_tools_templates" in grant) {
    const p = shaped(
      grant.standalone_tools_templates,
      (within: permission.standalone_tools_templates.Within) => (within === "attached" ? within : { within: standaloneToolsTemplatesWithin(within) }),
      { attached: { over: attached.standalone_tools_templates, tagging: attached.standalone_tools_templates_tagging } },
    );
    return p === null ? null : { standalone_tools_templates: p as standalone_tools_templates.Permission };
  }
  if ("connected_standalone_tools" in grant) {
    const p = shaped(
      grant.connected_standalone_tools,
      (within: permission.connected_standalone_tools.Within) => (within === "attached" ? within : { within: connectedStandaloneToolsWithin(within) }),
      { attached: { over: attached.connected_standalone_tools, tagging: attached.connected_standalone_tools_tagging } },
    );
    return p === null ? null : { connected_standalone_tools: p as connected_standalone_tools.Permission };
  }
  if ("dependency_tools" in grant) {
    const p = shaped(
      grant.dependency_tools,
      (within: permission.dependency_tools.Within) => (within === "attached" || within === "self" ? within : { within: dependencyToolsWithin(within) }),
      {
        attached: { over: attached.dependency_tools, tagging: attached.dependency_tools_tagging },
        own: { over: own.dependency_tools, tagging: own.dependency_tools_tagging },
      },
    );
    return p === null ? null : { dependency_tools: p as dependency_tools.Permission };
  }
  if ("postgres_compartments" in grant) {
    const p = shaped(grant.postgres_compartments, (within: permission.Reach<permission.postgres_compartments.Listed>) => ({ within: postgresCompartmentsWithin(within) }), {});
    return p === null ? null : { postgres_compartments: p as postgres_compartments.Permission };
  }
  if ("providers" in grant) {
    const p = shaped(grant.providers, (within: permission.Reach<permission.providers.Listed>) => ({ within: providersWithin(within) }), {});
    return p === null ? null : { providers: p as providers.Permission };
  }
  if ("providers_daemons" in grant) {
    return { providers_daemons: { actions: grant.providers_daemons.actions, within: providersWithin(grant.providers_daemons.within) } };
  }
  if ("daemons" in grant) {
    const p = shaped(grant.daemons, (within: permission.Reach<permission.daemons.Listed>) => ({ within: daemonsWithin(within) }), {});
    return p === null ? null : { daemons: p as daemons.Permission };
  }
  if ("accounts" in grant) {
    const p = shaped(grant.accounts, (within: permission.Reach<permission.accounts.Listed>) => ({ within: accountsWithin(within) }), {});
    return p === null ? null : { accounts: p as accounts.Permission };
  }
  if ("roles" in grant) {
    const p = shaped(grant.roles, (within: permission.Reach<permission.roles.Listed>) => ({ within: rolesWithin(within) }), {});
    return p === null ? null : { roles: p as roles.Permission };
  }
  if ("volumes" in grant) {
    const p = shaped(grant.volumes, (within: permission.Reach<permission.volumes.Listed>) => ({ within: volumesWithin(within) }), {});
    return p === null ? null : { volumes: p as volumes.Permission };
  }
  if ("postgres" in grant) {
    return { postgres: grant.postgres };
  }
  if ("events" in grant) {
    return { events: grant.events };
  }
  if ("images" in grant) {
    return { images: { actions: grant.images.actions, within: providersWithin(grant.images.within) } };
  }
  const p = shaped(grant.identities, (within: permission.Reach<permission.identities.Listed>) => ({ within: identitiesWithin(within) }), {});
  return p === null ? null : { identities: p as identities.Permission };
}

/** An agents `within` judged: the two words apart, `never_active` the agents that have never run, the rest a filter. */
function agentsJudged(within: permission.agents.Within): Judged<AgentsFilter> {
  if (within === "attached" || within === "self") {
    return within;
  }
  if (within === "never_active") {
    return { within: { active: "never" } };
  }
  if (within === "any") {
    return { within: "any" };
  }
  if ("agents" in within) {
    return { within: { agents: within.agents } };
  }
  return { within: tagged(within) as AgentsFilter };
}

/**
 * A declared reach as the daemon's `within`: `"any"` as it is, a list
 * as the filter `listed` makes of it, and tags as the filter `tags`
 * makes of them. The two filters are never one: a reach is a list or
 * tags and not both, so no filter made here names records and tags
 * together. `member` is the list's one member, which tells a list from
 * a tags test.
 */
function reach<L extends object, F>(within: permission.Reach<L>, member: string, listed: (list: L) => F): Within<F> {
  if (within === "any") {
    return "any";
  }
  return member in within ? listed(within as L) : (tagged(within as Tags) as F);
}

/**
 * A tags test as a filter of tags alone. A member that is empty is left
 * out, as the Rust's `skip_serializing_if = "Vec::is_empty"` leaves it
 * out: `{"all_tags":[]}` and `{}` read alike, and are written as `{}`.
 */
function tagged(test: Tags): Tags {
  return {
    ...(test.all_tags === undefined || test.all_tags.length === 0 ? {} : { all_tags: test.all_tags }),
    ...(test.any_tags === undefined || test.any_tags.length === 0 ? {} : { any_tags: test.any_tags }),
  };
}

function agentsTemplatesWithin(within: permission.Reach<permission.agents_templates.Listed>): Within<AgentsTemplatesFilter> {
  return reach(within, "ids", (listed) => ({ ids: listed.ids }));
}

function standaloneToolsWithin(within: permission.Reach<permission.standalone_tools.Listed>): Within<StandaloneToolsFilter> {
  return reach(within, "tools", (listed) => ({ tools: listed.tools }));
}

function standaloneToolsTemplatesWithin(within: permission.Reach<permission.standalone_tools_templates.Listed>): Within<StandaloneToolsTemplatesFilter> {
  return reach(within, "ids", (listed) => ({ ids: listed.ids }));
}

function connectedStandaloneToolsWithin(within: permission.Reach<permission.connected_standalone_tools.Listed>): Within<ConnectedStandaloneToolsFilter> {
  return reach(within, "tools", (listed) => ({ tools: listed.tools }));
}

function dependencyToolsWithin(within: permission.Reach<permission.dependency_tools.Listed>): Within<DependencyToolsFilter> {
  return reach(within, "tools", (listed) => ({ tools: listed.tools }));
}

function accountsWithin(within: permission.Reach<permission.accounts.Listed>): Within<AccountsFilter> {
  return reach(within, "identities", (listed) => ({ identities: listed.identities }));
}

function rolesWithin(within: permission.Reach<permission.roles.Listed>): Within<RolesFilter> {
  return reach(within, "names", (listed) => ({ names: listed.names }));
}

function daemonsWithin(within: permission.Reach<permission.daemons.Listed>): Within<DaemonsFilter> {
  return reach(within, "ids", (listed) => ({ ids: listed.ids }));
}

function identitiesWithin(within: permission.Reach<permission.identities.Listed>): Within<IdentitiesFilter> {
  return reach(within, "identities", (listed) => ({ identities: listed.identities }));
}

function volumesWithin(within: permission.Reach<permission.volumes.Listed>): Within<VolumesFilter> {
  return reach(within, "volumes", (listed) => ({ volumes: listed.volumes }));
}

function postgresCompartmentsWithin(within: permission.Reach<permission.postgres_compartments.Listed>): Within<PostgresCompartmentsFilter> {
  return reach(within, "compartments", (listed) => ({ compartments: listed.compartments }));
}

/** A reach over providers, through them, or over their Stores: the identities listed, or the tags. */
function providersWithin(within: permission.Reach<permission.providers.Listed>): Within<ProvidersReach> {
  return reach(within, "identities", (listed) => ({ identities: listed.identities }));
}
