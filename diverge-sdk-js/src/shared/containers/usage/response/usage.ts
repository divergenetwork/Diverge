// A count of bytes in use.

import { z } from "zod";

/** How much a container is using, in bytes, as the provider measured it when it answered: `{"bytes":435595145}`. */
export const Usage = z.object({
  /** The count, in bytes. */
  bytes: z.number().int().nonnegative(),
});
export type Usage = z.infer<typeof Usage>;
