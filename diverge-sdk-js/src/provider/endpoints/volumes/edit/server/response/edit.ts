// What a manager says an edit did.

import { z } from "zod";

/**
 * The size is what was asked for, the provider had no room for it,
 * or the volume holds more than it: the three things a provider can
 * answer an edit with without failing. Not on the wire: what a
 * provider's manager hands its handler.
 */
export const Edit = z.enum([
  /** The size is what was asked for. */
  "edited",
  /** The provider cannot reserve that many bytes; the volume is as it was. */
  "insufficient_capacity",
  /** The volume holds more than the size asked for; the volume is as it was. */
  "content_too_large",
]);
export type Edit = z.infer<typeof Edit>;
