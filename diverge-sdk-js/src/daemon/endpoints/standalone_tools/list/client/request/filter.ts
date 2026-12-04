// What narrows a list of tools.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Key } from "../../../../../../shared/permission/standalone_tools/key.js";
import { Creator } from "../../../../../creator/creator.js";
import { Mode } from "../../../../../../shared/containers/info/mode.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * The filter over tools: every member optional, and every one given
 * a condition a tool passes or does not. In a list request it is
 * flattened into the request and narrows what the daemon sends; in a
 * grant it is read as a test. A filter with no member given passes
 * everything. A member that lists candidates matches any one of them;
 * an empty list is absent, and matches everything.
 */
export const Filter = z.object({
  /** Exactly these tools, each by its template and index. Absent when empty, and then any tool. */
  tools: skipEmpty(z.array(Key)),
  /** Any one of these names, as a create gave them. */
  names: skipEmpty(z.array(z.string())),
  /** Made from any one of these templates, by id. */
  templates: skipEmpty(z.array(z.string())),
  /** Made by any one of these, directly. Absent when empty, and then made by anybody. */
  creators: skipEmpty(z.array(Creator)),
  /** Made from a template whose `mode` is any one of these. Absent when empty, and then either. */
  modes: skipEmpty(z.array(Mode)),
  /** Whether active — working, a call or a read in flight — `true`, or not, `false`; absent, either. */
  active: z.boolean().optional(),
  /** Whether deployed — its container up — or not; absent, either. */
  deployed: z.boolean().optional(),
  /** Attached directly to every one of these agents, by name. Absent when empty. */
  attached_agent_instances: skipEmpty(z.array(z.string())),
  /** Attached to every one of these agent templates, by id. Absent when empty. */
  attached_agent_templates: skipEmpty(z.array(z.string())),
  /** Every one of these among the thing's tags. Absent when empty, and then any tags. */
  all_tags: skipEmpty(z.array(z.string())),
  /** Any one of these among the thing's tags; with `all_tags`, both hold. Absent when empty. */
  any_tags: skipEmpty(z.array(z.string())),
  /** The earliest `created` to list, inclusive; absent, no earliest. */
  created_from: UtcDateTime.optional(),
  /** The latest `created` to list, inclusive; absent, no latest. */
  created_to: UtcDateTime.optional(),
});
export type Filter = z.infer<typeof Filter>;
