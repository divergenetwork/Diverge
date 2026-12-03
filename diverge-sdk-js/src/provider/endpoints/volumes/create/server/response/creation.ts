// What a manager says a creation did.

import { z } from "zod";

/**
 * The volume exists, or the provider had no room for it: the two
 * things a provider can answer without failing. A failure is the
 * manager's own error, outside this — and `insufficient_capacity` is
 * deliberately not one, because a caller has to be able to tell
 * "there is no room for that" from "something went wrong". Not on the
 * wire: what a provider's manager hands its handler.
 */
export const Creation = z.enum([
  /** The volume exists, at the size asked for. */
  "created",
  /** The provider cannot reserve that many bytes. Nothing exists. */
  "insufficient_capacity",
]);
export type Creation = z.infer<typeof Creation>;
