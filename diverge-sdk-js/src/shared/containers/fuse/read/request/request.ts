// Read a piece of a mounted file.

import { z } from "zod";
import { concat, takeU32, takeU64, u32, u64 } from "../../bytes.js";
import { RequestError } from "../../error.js";
import { put, take, utf8 } from "../../target.js";

const ENCODER = new TextEncoder();

/**
 * Read at most `length` bytes of a file of a mount from `offset`, by
 * the mount's id and the file's path in it. Answered with one
 * `read.response.Frame`.
 *
 *     [id_len: u16 BE][id: utf8…][path_len: u16 BE][path: utf8…][offset: u64 BE][length: u32 BE]
 *
 * Fixed fields follow the path, so the path carries a length prefix
 * here. On a file mount the path is empty. The piece is what the
 * kernel asked the mount for — one `read(2)`, one ask — and the answer
 * is at most `length` bytes: fewer at the end of the file, and none at
 * or past it. Nothing is read ahead, and nothing is kept.
 */
export const Request = z.object({
  /** The mount's id. */
  id: z.string(),
  /** The file's path inside the mount; empty for a file mount. */
  path: z.string(),
  /** Where the piece starts, in bytes from the file's start. */
  offset: z.number().int().nonnegative(),
  /** How many bytes at most. */
  length: z.number().int().min(0).max(0xffffffff),
});
export type Request = z.infer<typeof Request>;

/** The ask's bytes; an id or a path over 65535 bytes is a `RequestEncodeError`. */
export function encode(request: Request): Uint8Array {
  return concat(put(ENCODER.encode(request.id), "id_length"), put(ENCODER.encode(request.path), "path_length"), u64(request.offset), u32(request.length));
}

/** The ask out of the bytes after its kind. */
export function decode(bytes: Uint8Array): Request {
  const [id, rest] = take(bytes);
  const [path, piece] = take(rest);
  if (piece.length < 12) {
    throw new RequestError("truncated");
  }
  return { id: utf8(id, "id_utf8"), path: utf8(path, "path_utf8"), offset: takeU64(piece, 0), length: takeU32(piece, 8) };
}
