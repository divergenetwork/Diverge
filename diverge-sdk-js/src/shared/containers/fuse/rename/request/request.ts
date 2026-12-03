// Rename an entry of a mounted directory.

import { z } from "zod";
import { concat } from "../../bytes.js";
import { put, take, utf8 } from "../../target.js";

const ENCODER = new TextEncoder();

/**
 * Move an entry within one mount, by the mount's id and the two paths.
 * Answered with one ack.
 *
 *     [id_len: u16 BE][id: utf8…][from_len: u16 BE][from: utf8…][to: utf8…]
 *
 * Neither path is empty: the root is never moved. A file at `to` is
 * replaced whole, and a directory at `to` is the caller's to refuse.
 * The proxy sends no rename across mounts.
 */
export const Request = z.object({
  /** The mount's id. */
  id: z.string(),
  /** Where the entry is. */
  from: z.string(),
  /** Where it goes. */
  to: z.string(),
});
export type Request = z.infer<typeof Request>;

/** The ask's bytes; an id or a source path over 65535 bytes is a `RequestEncodeError`. */
export function encode(request: Request): Uint8Array {
  return concat(put(ENCODER.encode(request.id), "id_length"), put(ENCODER.encode(request.from), "path_length"), ENCODER.encode(request.to));
}

/** The ask out of the bytes after its kind. */
export function decode(bytes: Uint8Array): Request {
  const [id, rest] = take(bytes);
  const [from, to] = take(rest);
  return { id: utf8(id, "id_utf8"), from: utf8(from, "path_utf8"), to: utf8(to, "path_utf8") };
}
