// The client as a creator.

import { z } from "zod";
import { Identity } from "../../shared/identity.js";
import { Via } from "../../shared/via.js";

/**
 * The client itself: what made a thing over an endpoint, and what
 * every agent and tool of the client's descends from, one maker at
 * a time.
 */
export const Client = z.object({
  /** The account the create was served for: its identity. */
  identity: Identity,
  /** Whom the account asked for, where the request came with a `via`: see `Via`. Absent, itself. */
  via: Via.optional(),
});
export type Client = z.infer<typeof Client>;
