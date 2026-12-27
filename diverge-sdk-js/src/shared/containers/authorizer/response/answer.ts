// The program's answer.

import { z } from "zod";

/** What the program says: `{"authorized":true}` or `{"authorized":false}`. The body of its `2xx`. */
export const Answer = z.object({
  /** Whether the request may be served. */
  authorized: z.boolean(),
});
export type Answer = z.infer<typeof Answer>;
