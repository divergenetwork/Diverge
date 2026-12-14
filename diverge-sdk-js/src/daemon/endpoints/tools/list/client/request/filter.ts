// What narrows a list of dependency tools.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Key } from "../../../../../../shared/permission/dependency_tools/key.js";
import { Creator } from "../../../../../creator/creator.js";
import { Owner } from "../../../../../reference/owner.js";
import { Mode } from "../../../../../../shared/containers/info/mode.js";
import { Scope } from "../../../../../../shared/containers/info/scope.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * The filter over dependency tools: every member optional, and every one given
 * a condition a tool passes or does not. In a list request it is
 * flattened into the request and narrows what the daemon sends; in a
 * grant it is read as a test. A filter with no member given passes
 * everything. A member that lists candidates matches any one of them;
 * an empty list is absent, and matches everything.
 */
export const Filter = z.object({
  /** Exactly these tools, each by its template and whose it is. Absent when empty, and then any tool. */
  tools: skipEmpty(z.array(Key)),
  /** Of any one of these templates, by id. */
  ids: skipEmpty(z.array(z.string())),
  /** Owned by any one of these: an agent, named either way, or nobody. Absent when empty, and then any owner. */
  owners: skipEmpty(z.array(Owner)),
  /** Made by any one of these, directly. Absent when empty, and then made by anybody. */
  creators: skipEmpty(z.array(Creator)),
  /** Of any one of these modes, lazy or eager. Absent when empty, and then either. */
  modes: skipEmpty(z.array(Mode)),
  /** A tool whose `scope` is any one of these. Absent when empty, and then any scope. */
  scopes: skipEmpty(z.array(Scope)),
  /** Whether some agent's last registration declared it: `true`, or none did, `false`; absent, either. */
  depended: z.boolean().optional(),
  /** Depended on by every one of these agents, by name. Absent when empty. */
  agents: skipEmpty(z.array(z.string())),
  /** Whether its container runs now: `true`, or not, `false`; absent, either. */
  in_use: z.boolean().optional(),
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
