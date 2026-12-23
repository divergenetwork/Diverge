// One tool, as the civilization holds it.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Exposure } from "../../../../../../civilization/expose/exposure.js";
import { Creator } from "../../../../../../civilization/creator/creator.js";
import { Owner } from "../../../../../../civilization/key/owner.js";
import { Mode } from "../../../../../../shared/containers/info/mode.js";
import { Scope } from "../../../../../../shared/containers/info/scope.js";
import type { Key, Keyed } from "../../../../../../shared/listing/keyed.js";
import { Grant } from "../../../../../../shared/permission/grant.js";
import { Shown } from "../../../templates/shown.js";
import { Attached } from "./attached.js";
import { Run } from "./run.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * One tool: its template and its owner, which together name it, when
 * it was made, who made it, its tags, the template, with its
 * arguments where the request asked for them, the agents that have
 * it, and its run, if its container is up. The tags are the tool's
 * and not the template's: not in it, and not in its hash.
 *
 * # Another civilization's tool
 *
 * A tool an agent's record lists from another civilization is listed here
 * as well, its owner that civilization. This civilization knows what its agents'
 * records say of it and what it routed into it, and nothing of what
 * it is made from but what that civilization told on the connect: its
 * `template`, its `run`, its `permissions` and its `exposures` are
 * absent, and it carries no tags. Its `mode` is absent as well: how
 * that civilization keeps the tool running is that civilization's to know, and
 * this one holds it the same way whichever it is. Its `scope` is
 * `template`. It is `deployed` while a connect this civilization holds to
 * it, for any agent, is open — which one is for as long as an agent
 * lists the tool and the other civilization is reached.
 */
export const Listed = z.object({
  /** The template, by id: the lowercase hexadecimal SHA-256 of its canonical bytes, as `tools` states it. */
  id: z.string(),
  /** Whose the tool is: the one agent, or nobody in particular, as its image's scope decides; or another civilization. See `key.Owner`. */
  owner: Owner,
  /** How the tool is kept running, as its image's `mode` says: lazy, run while anything holds it, or eager, held as well by any agent that has it and any connect scope open on it. See `Mode`. Absent for another civilization's tool. */
  mode: Mode.optional(),
  /** How far the tool is shared, as its image's `scope` says: one per agent, or one for all. See `Scope`. Another civilization's tool is always `template`: a tool that is one agent's own is reached from no other civilization. */
  scope: Scope.optional(),
  /** When the tool was made: by the first registration that declared the template under this owner, or the first edit that listed it. On the wire an RFC 3339 timestamp in UTC. */
  created: UtcDateTime,
  /** Who made it: the agent whose registration first declared the template under this owner, or whoever's edit first listed it. One `Creator`, the direct maker; the maker's own maker is on the maker's list item. */
  creator: Creator,
  /** Its tags, sorted bytewise: what `tag` put on it and `untag` has not taken off. Absent when empty. */
  tags: skipEmpty(z.array(z.string())),
  /** The template: every member of it, as it was made, and its `arguments` only where the request said `"arguments": true`. See `Shown`. With the arguments it is the bytes the id is the hash of; without them it is not. Absent for another civilization's tool. */
  template: Shown.optional(),
  /** The agents that have it now — every agent whose LAST registration declared the template under this owner, and every agent whose record lists it, in the order they first had it, each with how: see `Attached`. At most one for a tool an agent owns. Absent when empty: a tool nothing but a connect keeps. */
  agents: skipEmpty(z.array(Attached)),
  /** Whether it is active now: working, a call or a read the civilization routed into it in flight — what its log marks `active`. */
  active: z.boolean(),
  /** When that last changed: the time its first call or read in flight began, if one is; the time its last ended, if not; absent for a tool never asked. */
  last_active: UtcDateTime.optional(),
  /** Whether its container is up now. */
  deployed: z.boolean(),
  /** When that last changed: the time its container came up, if it is up; the time it last went down, if not; absent for one never deployed. */
  last_deployed: UtcDateTime.optional(),
  /** Its run, while it is deployed: see `Run`. Absent while it does not run, and for another civilization's tool, which runs there. */
  run: Run.optional(),
  /** What its container declared it may ask of the civilization, at its registration when it last started: see `Grant`. Declared anew at every start, so it changes as the image does. Absent when empty — a tool whose container declared none, or has never started. */
  permissions: skipEmpty(z.array(Grant)),
  /** What of it is reached at a public URL, as each of its template's exposures came to. See `Exposure`. Absent when empty. */
  exposures: skipEmpty(z.array(Exposure)),
});
export type Listed = z.infer<typeof Listed>;

/**
 * Keyed by the template's id and the owner, which together name the
 * tool — the owner less an agent's name, which is carried beside it
 * and is not what names the agent.
 */
export const key: Keyed<Listed> = (listed) => ({ id: listed.id, owner: ownerKey(listed.owner) });

/**
 * The owner as a key: the agent by template and index, `template`, or
 * the other civilization with the way beyond it, an absent route written as
 * the empty one it is.
 */
function ownerKey(owner: Owner): Key {
  if (owner === "template") {
    return owner;
  }
  if ("agent" in owner) {
    return { agent: { template: owner.agent.template, index: owner.agent.index } };
  }
  const { civilization, route } = owner.civilization;
  return { civilization: { civilization, route: route ?? [] } };
}
