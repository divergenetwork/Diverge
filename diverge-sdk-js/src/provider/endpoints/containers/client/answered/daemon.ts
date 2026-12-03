// What the proxy answers the provider's half of a daemon connection
// with.

import type { Answered } from "../answered.js";
import * as daemon from "../../../../../shared/containers/daemon/client/frame.js";

/**
 * One client frame the program sent on the connection, owned: what
 * the provider's half of the pair carries, in the order the program
 * sent them. Nothing refuses.
 */
export const Daemon: Answered<daemon.Owned, never> = (payload) => ({ item: daemon.decode(payload) });
