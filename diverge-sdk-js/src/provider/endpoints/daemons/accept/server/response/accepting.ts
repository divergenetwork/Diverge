// The identity an accept is under.

import { z } from "zod";
import { Identity } from "../../../../../../shared/identity.js";

/**
 * The daemon accepts, under this identity: the one the provider
 * authorized the daemon's connection under, which is what connectors
 * name it by.
 */
export const Accepting = z.object({
  /** The identity connectors name the daemon by. */
  identity: Identity,
});
export type Accepting = z.infer<typeof Accepting>;
