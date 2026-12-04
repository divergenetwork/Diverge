// One dependency tool, as the daemon lists it.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Exposure } from "../../../../../../daemon/expose/exposure.js";
import { Creator } from "../../../../../../daemon/creator/creator.js";
import { Owner } from "../../../../../../daemon/key/owner.js";
import { Mode } from "../../../../../../shared/containers/info/mode.js";
import { Scope } from "../../../../../../shared/containers/info/scope.js";
import type { Key, Keyed } from "../../../../../../shared/listing/keyed.js";
import { Grant } from "../../../../../../shared/permission/grant.js";
import { Attached } from "./attached.js";
import { Run } from "./run.js";
import { Shown } from "./shown.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * One dependency tool of the caller's: its template and its owner,
 * which together name it, when it was made, who made it, its tags, the
 * template whole, the agents that depend on it, and its run, if its
 * container is up. The tags are the tool's and not the template's: not
 * in it, and not in its hash.
 */
export const Listed = z.object({
  /** The template, by id: the lowercase hexadecimal SHA-256 of its canonical bytes, as `dependency_tools` states it. An agent calls the tool's MCP tools by the id's first eight characters, as a prefix. */
  id: z.string(),
  /** Whose the tool is, as its image's scope decides: the one agent, or nobody. See `key::Owner`. */
  owner: Owner,
  /** How the tool is kept running, as its image's `mode` says: lazy, run while anything holds it, or eager, held as well by any agent attached to it. */
  mode: Mode,
  /** How far the tool is shared, as its image's `scope` says: one per agent, or one for all. */
  scope: Scope,
  /** Its number among all dependency tools ever made from the template, whatever their owners: the first is `1`, and no number is given twice. The template and the index name the tool once and for all, as an events party does. */
  index: z.number().int().nonnegative(),
  /** When the first registration that declared the template under this owner made the tool. On the wire an RFC 3339 timestamp in UTC. */
  created: UtcDateTime,
  /** Who made it: the agent whose registration first declared the template under this owner. One `Creator`, the direct maker; the maker's own maker is on the maker's list item. */
  creator: Creator,
  /** Its tags, sorted bytewise: what `tag` put on it and `untag` has not taken off. Absent when empty. */
  tags: skipEmpty(z.array(z.string())),
  /** The template, as the program declared it, its `arguments` only where the request asked for them: see `Shown`. */
  template: Shown,
  /** The agents that depend on it now — every agent whose LAST registration declared the template under this owner, in the order they first did, each with when it last did: see `Attached`. At most one for an instance tool. Absent when empty. */
  agents: skipEmpty(z.array(Attached)),
  /** Whether active now: a call or a read in flight. */
  active: z.boolean(),
  /** When that last changed; absent for a tool never asked. */
  last_active: UtcDateTime.optional(),
  /** Whether its container is up now. */
  deployed: z.boolean(),
  /** When that last changed; absent for one never deployed. */
  last_deployed: UtcDateTime.optional(),
  /** Its run, while it is deployed: see `Run`. Absent while it does not run. */
  run: Run.optional(),
  /** What its container declared it may ask of the daemon, at its registration when it last started. Declared anew at every start. Absent when empty — none declared, or never started. */
  permissions: skipEmpty(z.array(Grant)),
  /** What of it is reached at a public URL, as each of its template's exposures came to. Absent when empty, and empty while no agent's latest registration declares the tool. */
  exposures: skipEmpty(z.array(Exposure)),
});
export type Listed = z.infer<typeof Listed>;

/**
 * Keyed by the template's id and the owner, which together name the
 * dependency tool — the owner less an agent's name, which is carried
 * beside it and is not what names the agent.
 */
export const key: Keyed<Listed> = (listed) => ({ id: listed.id, owner: ownerKey(listed.owner) });

/** The owner as a key: the agent by template and index, or `template`. */
function ownerKey(owner: Owner): Key {
  if (owner === "template") {
    return owner;
  }
  return { agent: { template: owner.agent.template, index: owner.agent.index } };
}
