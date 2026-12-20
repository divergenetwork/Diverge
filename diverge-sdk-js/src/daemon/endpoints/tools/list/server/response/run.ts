// A tool's run.

import { z } from "zod";
import { Provider } from "../../../../../agent_log/provider.js";

/**
 * The tool's container, while it runs: where, and under what id. A
 * tool has at most one run — a lazy tool's while it is used, an
 * eager tool's for as long as the daemon keeps it up — and none
 * while its container is down: a tool between runs has no run until
 * it runs again.
 */
export const Run = z.object({
  /** The provider the container runs on. See `Provider`. For another daemon's tool, which runs on no provider of this daemon's, the identity is that daemon's. */
  provider: Provider,
  /** The container's id, as the provider's run answered it: empty for another daemon's tool, whose container is that daemon's. */
  id: z.string(),
});
export type Run = z.infer<typeof Run>;
