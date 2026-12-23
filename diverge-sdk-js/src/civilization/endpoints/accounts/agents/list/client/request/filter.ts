// What narrows a list of the agents accounts hold.

import { z } from "zod";
import { UtcDateTime } from "../../../../../../time.js";
import { Identity } from "../../../../../../../shared/identity.js";
import { skipEmpty } from "../../../../../../../wire/encode.js";

/**
 * The filter over the agents accounts hold: every member optional, and
 * every one given a condition an agent passes or does not. In a list
 * request it is flattened into the request and narrows what the civilization
 * sends. A filter with no member given passes every agent. A member
 * that lists candidates matches an agent that is any one of them, or
 * has any one of them; `all_tags` an agent that carries every one of
 * them, `any_tags` one that carries any one of them. An empty list is
 * absent, and matches every agent.
 */
export const Filter = z.object({
  /** Held by any one of these accounts, by identity. */
  identities: skipEmpty(z.array(Identity)),
  /** Of any one of these civilizations, by the identity of the civilization the agent is of: its `civilization_issuer` and `civilization_subject`. */
  civilizations: skipEmpty(z.array(Identity)),
  /** Made from any one of these templates on its civilization, by id. */
  templates: skipEmpty(z.array(z.string())),
  /** With any one of these tools attached, by tool template id. */
  tools: skipEmpty(z.array(z.string())),
  /** Every one of these among the agent's tags, as `tag` put them. Absent when empty, and then any tags. */
  all_tags: skipEmpty(z.array(z.string())),
  /** Any one of these among the agent's tags; with `all_tags`, both hold. Absent when empty, and then any tags. */
  any_tags: skipEmpty(z.array(z.string())),
  /** The earliest `created` to list, inclusive; absent, no earliest. */
  created_from: UtcDateTime.optional(),
  /** The latest `created` to list, inclusive; absent, no latest. */
  created_to: UtcDateTime.optional(),
});
export type Filter = z.infer<typeof Filter>;
