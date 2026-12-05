// Opening a connection: which one, and to which database.

import { z } from "zod";
import { Database } from "../../../../container_proxy/inside/postgres.js";

/**
 * The opening half of a connection: the id it is called by, and the
 * database it reaches.
 *
 * The party that opens the first half carries this — the proxy to its
 * server, the provider to its caller — with an id it minted and the
 * database the container's driver chose by the port it dialed; the
 * other half quotes the id alone, as a `Postgres`. The database rides
 * the opening half because nothing past the proxy reads a byte of the
 * connection either: the port was the only place the container said
 * which database it meant, and this is that choice carried out.
 *
 * Five bytes: the id, four big-endian, then the database, one byte —
 * `0` `instance`, `1` `template`, `2` `image`.
 */
export const Connect = z.object({
  /** What this connection is called, chosen by the party that opened it. */
  connection_id: z.number().int().min(0).max(0xffffffff),
  /** Which of the container's databases the connection reaches. */
  database: Database,
});
export type Connect = z.infer<typeof Connect>;

/** The bytes a connect occupies: the id's four, the database's one. */
export const CONNECT_LEN = 5;

/** The database's byte, in the order `Database` states them. */
const DATABASE_BYTES: readonly Database[] = ["instance", "template", "image"];

/**
 * A Postgres connect request that could not be read: `length`, a
 * payload that was not five bytes, carrying however many there were;
 * or `database`, a database byte that is none of the three, carrying
 * the byte.
 */
export class ConnectError extends Error {
  /** Which of the two ways it failed. */
  readonly kind: "length" | "database";
  /** How many bytes there were (`length`), or the database byte (`database`). */
  readonly value: number;

  constructor(kind: "length" | "database", value: number) {
    super(
      kind === "length"
        ? `postgres connect request is ${value} bytes, not ${CONNECT_LEN}`
        : `postgres connect request names database ${value}, which is none of 0, 1, 2`,
    );
    this.name = "ConnectError";
    this.kind = kind;
    this.value = value;
  }
}

/**
 * The id's four big-endian bytes, then the database's one. Named for
 * the type, because its module is flattened beside `Postgres`'s.
 */
export function encodeConnect(connect: Connect): Uint8Array {
  const out = new Uint8Array(CONNECT_LEN);
  new DataView(out.buffer).setUint32(0, connect.connection_id, false);
  out[4] = DATABASE_BYTES.indexOf(connect.database);
  return out;
}

/** The ask out of exactly five bytes; any other length, or a database byte that is none of the three, is a `ConnectError`. */
export function decodeConnect(bytes: Uint8Array): Connect {
  if (bytes.length !== CONNECT_LEN) {
    throw new ConnectError("length", bytes.length);
  }
  const database = DATABASE_BYTES[bytes[4]!];
  if (database === undefined) {
    throw new ConnectError("database", bytes[4]!);
  }
  return {
    connection_id: new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0, false),
    database,
  };
}
