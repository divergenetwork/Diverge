// That a provider relays daemon connections.

import { z } from "zod";

/**
 * The provider serves `daemons::accept` and `daemons::connect`: it
 * relays a daemon connection between two identities connected to it.
 * An object with no members: there is nothing to state but that it is
 * done, and a provider that relays none states no object at all. It
 * governs the two together, and says nothing of `discovery` or of
 * `messages`: a provider states any of the three without the others.
 */
export const ConnectionsCapabilities = z.strictObject({});
export type ConnectionsCapabilities = z.infer<typeof ConnectionsCapabilities>;
