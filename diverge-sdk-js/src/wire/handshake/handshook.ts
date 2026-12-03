// A connection past its handshake.

import type { Connection } from "../connection.js";
import type { Peer } from "./peer.js";

/**
 * The connection, handed back once its handshake is done — sealed, so
 * every frame from here on crosses the transport encrypted — and the
 * other end it is with.
 */
export interface Handshook {
  /** The connection, ready for a router or a session. */
  readonly connection: Connection;
  /** The other end, verified, and proven to hold the key its token names. */
  readonly peer: Peer;
}
