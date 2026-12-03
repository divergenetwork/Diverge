// What an ask names: a mount, and an entry in it.

import { z } from "zod";
import { concat } from "./bytes.js";
import { FuseError, RequestEncodeError, RequestError } from "./error.js";
import * as prefixed from "./prefixed.js";

const ENCODER = new TextEncoder();
const DECODER = new TextDecoder("utf-8", { fatal: true });

/**
 * One entry of one mount: the mount's id, and the entry's path
 * relative to the mount root — empty for a file mount, and for a
 * directory mount's root.
 *
 *     [id_len: u16 BE][id: utf8…][path: utf8…]
 *
 * The path runs to the end of the payload, so it needs no prefix and
 * takes any length. This is the whole ask for `stat`, `list`, `remove`
 * and `mkdir`, each of which is answered by its own frame.
 */
export const Target = z.object({
  /** The mount's id. */
  id: z.string(),
  /** The entry's path inside the mount, `/`-separated, no leading slash; empty is the mount itself. */
  path: z.string(),
});
export type Target = z.infer<typeof Target>;

/** `text` as UTF-8, or the request error `kind`. */
export function utf8(bytes: Uint8Array, kind: "id_utf8" | "path_utf8"): string {
  try {
    return DECODER.decode(bytes);
  } catch {
    throw new RequestError(kind);
  }
}

/** `bytes` behind their length, or the encode error `kind` for more than 65535. */
export function put(bytes: Uint8Array, kind: "id_length" | "path_length"): Uint8Array {
  if (bytes.length > 0xffff) {
    throw new RequestEncodeError(kind, bytes.length);
  }
  return prefixed.put(bytes);
}

/** The run behind its length, and the rest; a short one is the request error `truncated`. */
export function take(bytes: Uint8Array): [Uint8Array, Uint8Array] {
  try {
    return prefixed.take(bytes);
  } catch (error) {
    if (error instanceof FuseError) {
      throw new RequestError("truncated");
    }
    throw error;
  }
}

/** The target's bytes; an id over 65535 bytes is `id_length`. */
export function encode(target: Target): Uint8Array {
  return concat(put(ENCODER.encode(target.id), "id_length"), ENCODER.encode(target.path));
}

/** The target out of the bytes after the ask's kind. */
export function decode(bytes: Uint8Array): Target {
  const [id, path] = take(bytes);
  return { id: utf8(id, "id_utf8"), path: utf8(path, "path_utf8") };
}
