// Set a mounted entry's attributes.

import { z } from "zod";
import { concat } from "../../bytes.js";
import { FuseError, RequestError } from "../../error.js";
import { put, take, utf8 } from "../../target.js";
import * as attrs from "../attrs.js";

const ENCODER = new TextEncoder();

/**
 * Set some of an entry's attributes, by the mount's id and the entry's
 * path in it. Answered with one ack.
 *
 *     [id_len: u16 BE][id: utf8…][attrs: 29 bytes][path: utf8…]
 *
 * The attributes precede the path, so the path runs to the end and
 * needs no prefix. What is not set is left as it is; what is set is set
 * as the caller's storage sets it, and a caller that cannot answers ok
 * and keeps what it has.
 */
export const Request = z.object({
  /** The mount's id. */
  id: z.string(),
  /** The entry's path inside the mount; empty for a file mount, and for a directory mount's root. */
  path: z.string(),
  /** Which attributes, and to what. */
  attrs: attrs.Attrs,
});
export type Request = z.infer<typeof Request>;

/** The ask's bytes; an id over 65535 bytes is a `RequestEncodeError`. */
export function encode(request: Request): Uint8Array {
  return concat(put(ENCODER.encode(request.id), "id_length"), attrs.encode(request.attrs), ENCODER.encode(request.path));
}

/** The ask out of the bytes after its kind. */
export function decode(bytes: Uint8Array): Request {
  const [id, rest] = take(bytes);
  let read: [attrs.Attrs, Uint8Array];
  try {
    read = attrs.decode(rest);
  } catch (error) {
    if (error instanceof FuseError) {
      throw new RequestError("truncated");
    }
    throw error;
  }
  const [set, path] = read;
  return { id: utf8(id, "id_utf8"), path: utf8(path, "path_utf8"), attrs: set };
}
