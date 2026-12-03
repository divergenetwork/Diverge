// Which daemon connection a channel belongs to.

import { z } from "zod";

/**
 * One daemon connection, by the id the proxy minted when the program
 * dialed `/daemon`: what both halves of the pair carry, and the only
 * thing that ties them together. Four bytes, the id big-endian, and
 * nothing else: the id is unique among the connections the proxy has
 * announced and the caller has not finished, and the proxy does not
 * reuse one while either half is open.
 */
export const Daemon = z.object({
  /** The connection, by the id the proxy minted. */
  connection_id: z.number().int().min(0).max(0xffffffff),
});
export type Daemon = z.infer<typeof Daemon>;

/** The bytes an id occupies. */
export const CONNECTION_ID_LEN = 4;

/** A daemon connection ask that is not exactly four bytes: how many it was. */
export class DaemonError extends Error {
  /** Which: the one way four bytes fail. */
  readonly kind = "length";
  /** How many bytes there were. */
  readonly length: number;

  constructor(length: number) {
    super(`daemon connection ask is ${length} bytes, not ${CONNECTION_ID_LEN}`);
    this.name = "DaemonError";
    this.length = length;
  }
}

/** The four bytes. */
export function encode(daemon: Daemon): Uint8Array {
  const out = new Uint8Array(CONNECTION_ID_LEN);
  new DataView(out.buffer).setUint32(0, daemon.connection_id, false);
  return out;
}

/** The ask out of exactly four bytes; any other length is a `DaemonError`. */
export function decode(bytes: Uint8Array): Daemon {
  if (bytes.length !== CONNECTION_ID_LEN) {
    throw new DaemonError(bytes.length);
  }
  return { connection_id: new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0, false) };
}
