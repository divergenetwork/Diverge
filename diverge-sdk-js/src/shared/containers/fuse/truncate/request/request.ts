// Truncate a mounted file.

import { z } from "zod";
import { concat, takeU64, u64 } from "../../bytes.js";
import { RequestError } from "../../error.js";
import { put, take, utf8 } from "../../target.js";

const ENCODER = new TextEncoder();

/**
 * Set a file of a mount to `size` bytes, by the mount's id and the
 * file's path in it. Answered with one ack.
 *
 *     [id_len: u16 BE][id: utf8…][size: u64 BE][path: utf8…]
 *
 * The size precedes the path, so the path runs to the end and needs no
 * prefix. A file longer than `size` loses its tail; one shorter gains
 * zeros; a file that does not exist yet is made, of that length.
 */
export const Request = z.object({
  /** The mount's id. */
  id: z.string(),
  /** The file's path inside the mount; empty for a file mount. */
  path: z.string(),
  /** The length the file has after, in bytes. */
  size: z.number().int().nonnegative(),
});
export type Request = z.infer<typeof Request>;

/** The ask's bytes; an id over 65535 bytes is a `RequestEncodeError`. */
export function encode(request: Request): Uint8Array {
  return concat(put(ENCODER.encode(request.id), "id_length"), u64(request.size), ENCODER.encode(request.path));
}

/** The ask out of the bytes after its kind. */
export function decode(bytes: Uint8Array): Request {
  const [id, rest] = take(bytes);
  if (rest.length < 8) {
    throw new RequestError("truncated");
  }
  return { id: utf8(id, "id_utf8"), path: utf8(rest.subarray(8), "path_utf8"), size: takeU64(rest, 0) };
}
