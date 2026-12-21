// A request served through other daemons: the member every request of
// the daemon's wire may carry.

import { z } from "zod";
import { DaemonId } from "../daemon/endpoints/daemons/id.js";

/**
 * Where a request is served: through other daemons, by the IDs of this
 * daemon's records of them, and of each next daemon's records in turn,
 * see `daemons`. Every request carries this as an optional member,
 * `relay`, an array of IDs; absent or empty, the request is served by
 * the daemon it was sent to. A daemon that reads a request with `relay`
 * takes the first ID off, judges that the caller
 * may relay to that record — the daemons grant's `relay` reaching it, and
 * nothing else — and puts the request on a connection to the remote, one
 * of those it keeps to the record, as the account the record names, with
 * the rest as its `relay` and the client it read the request from added to
 * its `via` (see `Via`), carrying every frame both ways until the remote
 * finishes. The requests a daemon reads off one connection for one remote
 * are put there in the order it read them, and read there in that order.
 * The remote's scope ends with the request: when the remote finishes it,
 * when the client cancels it, and when the client is gone; the connection
 * goes on carrying whatever else is on it. The remote judges the next
 * ID, and the request, as that account's. An ID is the hash of what its
 * record reaches and as whom, so no daemon along the route can re-point
 * a hop: it holds the record the ID names, or none, and refuses. A relay
 * the daemon will not make is answered as the request's own `forbidden`
 * or `error`.
 */
export const Relay = z.array(DaemonId);
export type Relay = z.infer<typeof Relay>;
