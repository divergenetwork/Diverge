// The provider asking for a write's content.

import { z } from "zod";

/**
 * Send the content for a write. Opened by the provider, on its own
 * channel, in answer to a `write_path` request the client opened on
 * one of its; it names the write, by the id the client chose, because
 * channels are numbered per SENDER and neither side's header can name
 * the other's. Four big-endian bytes.
 */
export const Request = z.object({
  /** The write being asked about, quoted from the `write_path` request that opened it. */
  write_id: z.number().int().min(0).max(0xffffffff),
});
export type Request = z.infer<typeof Request>;

/** The bytes a write id occupies. */
export const WRITE_ID_LEN = 4;

/** A content request that was not four bytes: how many it was. */
export class RequestError extends Error {
  /** Which: the one way to fail. */
  readonly kind = "length";
  /** How many bytes there were. */
  readonly length: number;

  constructor(length: number) {
    super(`write content request is ${length} bytes, not ${WRITE_ID_LEN}`);
    this.name = "RequestError";
    this.length = length;
  }
}

/** Four big-endian bytes. */
export function encode(request: Request): Uint8Array {
  const out = new Uint8Array(WRITE_ID_LEN);
  new DataView(out.buffer).setUint32(0, request.write_id, false);
  return out;
}

/** The request out of exactly four bytes; any other length is a `RequestError`. */
export function decode(bytes: Uint8Array): Request {
  if (bytes.length !== WRITE_ID_LEN) {
    throw new RequestError(bytes.length);
  }
  return { write_id: new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0, false) };
}
