// The database that lives with the caller, dialed for a container.

import type { Database } from "../../container_proxy/inside/postgres.js";

/**
 * How a caller carries a container's database connection to a
 * database it holds.
 *
 * Something inside the container dialed Postgres; the provider
 * carried the connection out as a pair of channels correlated by a
 * connection id, the provider's half naming the database the
 * container's driver chose by the port it dialed, and the executor
 * hands the id, the database and both halves here: what the
 * container writes arrives on `fromContainer`, verbatim, one piece per
 * frame, and ends when the container's socket does; what the database
 * says goes back as the iterable handed back, likewise verbatim, and
 * its end is the database closing the connection. Nothing is parsed.
 *
 * `undefined` declines the dial: the executor finishes the provider's
 * channel with nothing, and the container's socket is shut. pgwire is
 * client-first, so the first bytes on `fromContainer` are the
 * container's startup message, already waiting.
 */
export interface PostgresDialer {
  /** Dial for one connection to `database`, or decline with `undefined`. */
  dial(connectionId: number, database: Database, fromContainer: AsyncIterable<Uint8Array>): Promise<AsyncIterable<Uint8Array> | undefined>;
}
