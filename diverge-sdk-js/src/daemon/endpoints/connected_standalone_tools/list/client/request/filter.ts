// What narrows a list of connected tools.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Key } from "../../../../../../shared/permission/connected_standalone_tools/key.js";
import { Creator } from "../../../../../creator/creator.js";
import { DaemonId } from "../../../../daemons/id.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * The filter over connected tools: every member optional, and every
 * one given a condition a tool passes or does not. In a list request
 * it is flattened into the request and narrows what the daemon sends;
 * in a grant it is read as a test. A filter with no member given
 * passes everything. A member that lists candidates matches any one
 * of them; an empty list is absent, and matches everything.
 */
export const Filter = z.object({
  /** Exactly these tools, each by the daemon it is on, the tool there, and its index. Absent when empty, and then any tool. */
  tools: skipEmpty(z.array(Key)),
  /** Any one of these names, as a create gave them. */
  names: skipEmpty(z.array(z.string())),
  /** On any one of these daemons, by the ID of this daemon's record of each, as the create named it — the tool's `daemon`. Absent when empty, and then on any. */
  daemons: skipEmpty(z.array(DaemonId)),
  /** Made by any one of these, directly. Absent when empty, and then made by anybody. */
  creators: skipEmpty(z.array(Creator)),
  /** Whether active — a call or a read the daemon routed into it in flight — `true`, or not, `false`; absent, either. */
  active: z.boolean().optional(),
  /** Whether deployed — its connect held — or not; absent, either. */
  deployed: z.boolean().optional(),
  /** Attached directly to every one of these agents, by name. Absent when empty. */
  attached_agent_instances: skipEmpty(z.array(z.string())),
  /** Attached to every one of these agent templates, by id. Absent when empty. */
  attached_agent_templates: skipEmpty(z.array(z.string())),
  /** Every one of these among the tool's tags. Absent when empty, and then any tags. */
  all_tags: skipEmpty(z.array(z.string())),
  /** Any one of these among the tool's tags; with `all_tags`, both hold. Absent when empty. */
  any_tags: skipEmpty(z.array(z.string())),
  /** The earliest `created` to list, inclusive; absent, no earliest. */
  created_from: UtcDateTime.optional(),
  /** The latest `created` to list, inclusive; absent, no latest. */
  created_to: UtcDateTime.optional(),
});
export type Filter = z.infer<typeof Filter>;
