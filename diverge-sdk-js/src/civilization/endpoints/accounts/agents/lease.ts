// When an agent's lease ends.

import { z } from "zod";
import { UtcDateTime } from "../../../time.js";

/** An agent's lease, as a create or a renew answers it: when it ends. `{"expires":…}`. */
export const Lease = z.object({
  /** When the lease ends, unless it is renewed first. On the wire an RFC 3339 timestamp in UTC. */
  expires: UtcDateTime,
});
export type Lease = z.infer<typeof Lease>;
