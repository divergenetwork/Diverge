// One entry of a listed directory, owned.

import { z } from "zod";
import { Kind } from "./entry.js";

/**
 * One entry of a listed directory, owned: what a `readdir` shows, as a
 * caller's server or a provider's volume answers a `list` before it is
 * an `Entry` on the wire.
 */
export const Listed = z.object({
  /** The entry's name, one path component. */
  name: z.string(),
  /** File or directory. */
  kind: Kind,
});
export type Listed = z.infer<typeof Listed>;
