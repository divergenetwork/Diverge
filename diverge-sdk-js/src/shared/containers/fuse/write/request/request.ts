// Write a mounted file.

import { z } from "zod";
import { concat, takeU64, u64 } from "../../bytes.js";
import { RequestError } from "../../error.js";
import { put, take, utf8 } from "../../target.js";

const ENCODER = new TextEncoder();

/**
 * Write a piece of a file of a mount in place at `offset`, by the
 * mount's id and the file's path in it. Answered with one ack.
 *
 *     [id_len: u16 BE][id: utf8…][path_len: u16 BE][path: utf8…][offset: u64 BE][bytes…]
 *
 * The bytes follow the path, so the path carries a length prefix here.
 * The piece is what the kernel handed the mount — one `write(2)`, one
 * ask — and it lands where it says: a file that does not exist yet is
 * made by this, one shorter than the offset is extended with zeros to
 * it, and the bytes at and after the offset are replaced by these.
 */
export const Request = z.object({
  /** The mount's id. */
  id: z.string(),
  /** The file's path inside the mount; empty for a file mount. */
  path: z.string(),
  /** Where the piece lands, in bytes from the file's start. */
  offset: z.number().int().nonnegative(),
  /** The piece, verbatim. Empty writes nothing and makes the file. */
  bytes: z.custom<Uint8Array>((value) => value instanceof Uint8Array),
});
export type Request = z.infer<typeof Request>;

/** The ask's bytes; an id or a path over 65535 bytes is a `RequestEncodeError`. */
export function encode(request: Request): Uint8Array {
  return concat(put(ENCODER.encode(request.id), "id_length"), put(ENCODER.encode(request.path), "path_length"), u64(request.offset), request.bytes);
}

/** The ask out of the bytes after its kind. */
export function decode(bytes: Uint8Array): Request {
  const [id, rest] = take(bytes);
  const [path, piece] = take(rest);
  if (piece.length < 8) {
    throw new RequestError("truncated");
  }
  return { id: utf8(id, "id_utf8"), path: utf8(path, "path_utf8"), offset: takeU64(piece, 0), bytes: piece.subarray(8) };
}
