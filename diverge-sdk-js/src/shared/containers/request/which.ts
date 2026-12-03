// Which record of its template a container is.

import { z } from "zod";
import { Owner } from "../../../daemon/key/owner.js";

/**
 * Which of the records made from its template a container is: the
 * caller's word, beside the template's id, for which one this is — an
 * agent's or a standalone tool's index, a dependency tool's owner.
 * Externally tagged, snake case, and laid flat beside `template`
 * wherever it is carried: `"index":3`, or `"owner":"template"`, or
 * `"owner":{"agent":{"template":…,"index":…}}`.
 */
export const Which = z.union([
  /** An agent's or a standalone tool's: its number among all the records the caller ever made from the template. */
  z.strictObject({ index: z.number().int().nonnegative() }),
  /** A dependency tool's: whose it is. */
  z.strictObject({ owner: Owner }),
]);
export type Which = z.infer<typeof Which>;
