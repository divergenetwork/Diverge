// Naming a connection.

import { z } from "zod";

/**
 * Which connection a channel is one half of. The provider opens its
 * half carrying this with an id it minted, and the caller opens the
 * other half quoting the same id: that is the whole of the
 * correlation. The id is the provider's to choose and keep unique
 * among the connections it has open in this scope; reusing one after
 * both channels have finished is fine. Not the channel it arrived on,
 * because channels are numbered per SENDER, and neither side's header
 * can name the other's. Four big-endian bytes.
 */
export const Postgres = z.object({
  /** What this connection is called, chosen by the provider. */
  connection_id: z.number().int().min(0).max(0xffffffff),
});
export type Postgres = z.infer<typeof Postgres>;

/** The bytes a connection id occupies. */
export const CONNECTION_ID_LEN = 4;

/** A Postgres channel request that was not four bytes: how many it was. */
export class PostgresError extends Error {
  /** Which: the one way to fail. */
  readonly kind = "length";
  /** How many bytes there were. */
  readonly length: number;

  constructor(length: number) {
    super(`postgres connection request is ${length} bytes, not ${CONNECTION_ID_LEN}`);
    this.name = "PostgresError";
    this.length = length;
  }
}

/** Four big-endian bytes. */
export function encode(postgres: Postgres): Uint8Array {
  const out = new Uint8Array(CONNECTION_ID_LEN);
  new DataView(out.buffer).setUint32(0, postgres.connection_id, false);
  return out;
}

/** The ask out of exactly four bytes; any other length is a `PostgresError`. */
export function decode(bytes: Uint8Array): Postgres {
  if (bytes.length !== CONNECTION_ID_LEN) {
    throw new PostgresError(bytes.length);
  }
  return { connection_id: new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0, false) };
}
