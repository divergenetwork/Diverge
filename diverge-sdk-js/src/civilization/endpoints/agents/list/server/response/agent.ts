// One agent, as the civilization lists it.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Creator } from "../../../../../../civilization/creator/creator.js";
import { Listing } from "../../../edit/client/request/listing.js";
import type { Keyed } from "../../../../../../shared/listing/keyed.js";
import { Grant } from "../../../../../../shared/permission/grant.js";
import { Provider } from "../../../../../agent_log/provider.js";
import { skipEmpty } from "../../../../../../wire/encode.js";
import { CivilizationId } from "../../../../civilizations/id.js";

/**
 * This civilization's record of an agent held on another civilization, by this
 * civilization's account there, as one of that account's `accounts.agents`.
 * The civilization keeps it in step with the agent: held, with exactly the
 * tools of that civilization and route the agent lists, while it lists any,
 * and deleted once it lists none. The rules:
 *
 * 1. **In step, or pending.** `pending` is whether the other civilization
 *    is still to be brought in step: a sync that failed, which the
 *    civilization tries again, waiting 5 seconds after the first failure and
 *    twice as long after each that follows, to 5 minutes; and at
 *    every start of the agent and of the civilization.
 * 2. **Renewed.** A record in step is renewed at the civilization's start
 *    and every 24 hours after. One whose lease ends before it is
 *    renewed is dropped here as it is there; the next sync makes it
 *    again where the agent still lists a tool of that civilization.
 */
export const External = z.object({
  /** The civilization record the agent is held through. */
  civilization: CivilizationId,
  /** The route beyond it, as the agent's tool entries name it. Absent when empty. */
  route: skipEmpty(z.array(CivilizationId)),
  /** When its lease there ends, as that civilization last answered. Absent before the first answer. */
  expires: UtcDateTime.optional(),
  /** Whether the other civilization is still to be brought in step: rule 1. */
  pending: z.boolean(),
  /** Why the last attempt failed, in words, while `pending`. Absent otherwise. */
  error: z.string().optional(),
});
export type External = z.infer<typeof External>;

/**
 * One agent of the caller's: what the civilization knows of it without
 * reading its log.
 *
 * Everything here the civilization holds for the agent's life, so a list
 * costs no more than the agents it names. What an agent has SAID is its
 * `logs`, read separately; what it was made from is its template's,
 * named by id, and its mounts are the create's, and neither is repeated
 * here.
 */
export const Agent = z.object({
  /** The name, as its create gave it, if it gave one; absent for an agent made with none, which is reached by its template and its index alone. */
  name: z.string().optional(),
  /** The template it was made from, by id: the hash a `templates.create` answered, and what a `templates.list` names it by. */
  template: z.string(),
  /** Its number among all agents the civilization ever made from that template, deleted ones included: the first made is `1`, each after is one more, and no number is given twice. The template and the index together name the agent once and for all, where a name is free again once the agent is deleted. */
  index: z.number().int().nonnegative(),
  /** Who made it: the client, over an endpoint, or the agent or the tool of the client's that did so through the civilization. One `Creator`, the direct maker; the maker's own maker is on the maker's list item. */
  creator: Creator,
  /** When the create made it. */
  created: UtcDateTime,
  /** Whether the agent is active now: working, a loop running in it. Whether its container is up is `deployed`. */
  active: z.boolean(),
  /** When that last changed: the time its loop began, if one runs; the time its last loop ended, if not; absent for an agent that has never run a loop. */
  last_active: UtcDateTime.optional(),
  /** Whether its container is up now. */
  deployed: z.boolean(),
  /** When that last changed; absent for one never deployed. */
  last_deployed: UtcDateTime.optional(),
  /** The provider it is deployed on, or was last; absent for an agent never deployed. See `Provider`. */
  provider: Provider.optional(),
  /** The `logs_index` of its latest log item: how long its log is, and where a read that wants only what comes next starts. `0` for an empty log. */
  logs_index: z.number().int().nonnegative(),
  /** The tools its record lists, each keyed by the id of its tool template, its value where it runs — `{}` for a tool of this civilization, or another civilization: what an `edit` gave it, as it stands. See `Listing`. Absent when empty. The `tools` list reports the same from the other side. */
  tools: skipEmpty(z.record(z.string(), Listing)),
  /** The tool templates its LAST registration declared, by id, in the order it first declared them, each once: the tools it has as dependencies now, as `tools` lists them from the other side. A registration replaces them whole. A template here may be among `tools` as well: the agent has that tool once. Absent when empty — an agent that never registered, or declared nothing. */
  dependencies: skipEmpty(z.array(z.string())),
  /** What its container declared it may ask of the civilization, at its registration when it last started. Declared anew at every start, so it changes as the image does. Absent when empty — an agent whose container declared none, or has never started. */
  permissions: skipEmpty(z.array(Grant)),
  /** Its tags, sorted bytewise: what `tag` put on it and `untag` has not taken off. Absent when empty. */
  tags: skipEmpty(z.array(z.string())),
  /** Where it is held on other civilizations: one `External` for each civilization and route it lists a tool of, or still owes a delete. Absent when empty. */
  external: skipEmpty(z.array(External)),
});
export type Agent = z.infer<typeof Agent>;

/**
 * An agent deleted here that is still held on another civilization: what is
 * left of it until each of its `External` records is done with.
 */
export const Deleted = z.object({
  /** The template it was made from, by id. */
  template: z.string(),
  /** Its number among the agents made from that template. */
  index: z.number().int().nonnegative(),
  /** Where it is still held, each owing a delete. Never empty: an item with none left is removed. */
  external: z.array(External),
});
export type Deleted = z.infer<typeof Deleted>;

/**
 * One item of an agents list or get: an agent, or what is left of one
 * deleted that is still held elsewhere. Tagged `kind`:
 * `{"kind":"agent",…}` or `{"kind":"deleted",…}`.
 */
export const Item = z.discriminatedUnion("kind", [
  /** An agent: see `Agent`. */
  z.object({ kind: z.literal("agent"), ...Agent.shape }),
  /** An agent deleted, still held elsewhere: see `Deleted`. */
  z.object({ kind: z.literal("deleted"), ...Deleted.shape }),
]);
export type Item = z.infer<typeof Item>;

/** The agent, where the item is one that is not deleted; `null` for a deleted one. */
export function agent(item: Item): Agent | null {
  if (item.kind !== "agent") {
    return null;
  }
  const { kind: _, ...agent } = item;
  return agent;
}

/**
 * Keyed by the template and the index, which together name the agent
 * once and for all; the name is not in it. A deleted agent's index is
 * never given again, so the two kinds never share a key.
 */
export const key: Keyed<Item> = (item) => ({ template: item.template, index: item.index });
