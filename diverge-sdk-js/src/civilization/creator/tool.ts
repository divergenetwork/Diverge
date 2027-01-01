// A tool as a creator.

import { z } from "zod";
import { Owner } from "../key/owner.js";

/**
 * A tool of the client's that made something, named once and for all
 * by the template it was made from and whose it is: see `key.Tool`.
 * Its members sit beside the creator's own `type`:
 * `{"type":"tool","template":…,"owner":…}`.
 */
export const Tool = z.object({
  /** The tool template the tool was made from, by id. */
  template: z.string(),
  /** Whose the tool is: see `key.Owner`. */
  owner: Owner,
});
export type Tool = z.infer<typeof Tool>;
