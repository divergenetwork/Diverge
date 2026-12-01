// That a provider lists the identities announced on it.

import { z } from "zod";

/**
 * The provider serves `daemons::announce` and `daemons::list`: an
 * identity connected to it may be announced there, and found. An
 * object with no members: there is nothing to state but that it is
 * done, and a provider on which none is announced or listed states no
 * object at all. It governs the two together, and says nothing of
 * `connections` or of `messages`: a provider states any of the three
 * without the others.
 */
export const DiscoveryCapabilities = z.strictObject({});
export type DiscoveryCapabilities = z.infer<typeof DiscoveryCapabilities>;
