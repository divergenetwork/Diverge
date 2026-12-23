// What narrows a list of volumes.

import { z } from "zod";
import { UtcDateTime } from "../../../../../time.js";
import { Key } from "../../../../../../shared/permission/volumes/key.js";
import { Mode } from "../../../../../../provider/endpoints/volumes/mode.js";
import { Identity } from "../../../../../agent_log/identity.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * The filter over volumes: every member optional, and every one given
 * a condition a volume passes or does not. In a list request it is
 * flattened into the request and narrows what the civilization sends; in a
 * grant it is read as a test. A filter with no member given passes
 * everything. A member that lists candidates matches any one of them;
 * an empty list is absent, and matches everything.
 */
export const Filter = z.object({
  /** Exactly these volumes, each by the provider that holds it and its name there, together. Absent when empty, and then any volume. */
  volumes: skipEmpty(z.array(Key)),
  /** Held by any one of these providers. */
  providers: skipEmpty(z.array(Identity)),
  /** Any one of these names, on whichever provider. */
  names: skipEmpty(z.array(z.string())),
  /** In any one of these modes. */
  modes: skipEmpty(z.array(Mode)),
  /** Whether some agent or tool of the civilization's names it in its mounts: `true`, or none, `false`; absent, either. */
  mounted: z.boolean().optional(),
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
