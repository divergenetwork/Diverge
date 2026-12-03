// The daemon that accepts connections from other daemons through a
// provider, one connection at a time.

import type * as client from "../../shared/daemons/client.js";
import type * as server from "../../shared/daemons/server.js";
import type { Connection } from "../../shared/daemons/connection.js";

/**
 * What takes a daemon connection another daemon opened through the
 * provider: the acceptor's session for that connection, which it
 * holds for the connection's life.
 *
 * Every time a connector names this daemon on a `daemons.connect`,
 * the provider announces the connection on the accept scope with a
 * `Connection` — who to the provider, and from where — and this is
 * asked for it. Taking it means handing back the messages the daemon
 * sends on it; declining means handing back `undefined`, which
 * finishes the provider's half with nothing and refuses the
 * connector. See `shared.daemons` for what crosses.
 *
 * Both directions: `fromConnector` carries every message the
 * connector sends, in order, and ends when the connector is gone; the
 * iterable handed back carries every message the daemon sends, in
 * order, and its end hangs the connection up. Neither side is read by
 * anything between.
 *
 * The handshake is the connection's: the first message on
 * `fromConnector` is the connector's token, and the first the daemon
 * sends must be its own. A connector not accepted is one the stream
 * ends on, sending nothing. Nothing is retried.
 *
 * The stream is handed back before the first message: nothing reaches
 * `fromConnector` until `accept` has answered, so an `accept` that
 * waits on `fromConnector` never answers. `undefined` is for what the
 * `Connection` alone decides.
 */
export interface Acceptor {
  /** Take the connection, or decline it with `undefined`. */
  accept(connection: Connection, fromConnector: AsyncIterable<client.Owned>): Promise<AsyncIterable<server.Owned> | undefined>;
}
