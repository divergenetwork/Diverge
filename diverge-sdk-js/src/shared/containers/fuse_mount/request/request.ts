// Where to mount, under what id, and which kind.

import { z } from "zod";
import { jsonOf } from "../../../../wire/decode.js";
import { json } from "../../../../wire/encode.js";
import { Kind } from "../../fuse/entry.js";

/**
 * Serve one more file or directory into the running container. Opened
 * on the run's scope at any time after the id. The mount is what a
 * `FuseMount` of the run's request is — the same path rules, the same
 * asks under the same id — with the kind said here, since there is no
 * list to put it on.
 */
export const Request = z.object({
  /**
   * Where the mount appears inside the container, as path components
   * from its root: not the root, no component empty, `.` or `..`, and
   * no mount's the container holds, inside none and holding none.
   */
  container_path: z.array(z.string()),
  /** The caller's own id for the mount, echoed back on every ask the provider sends for it: not one the container holds a FUSE mount under. */
  id: z.string(),
  /** One file, or a tree. */
  kind: Kind,
});
export type Request = z.infer<typeof Request>;

/** Its JSON. */
export function encode(request: Request): Uint8Array {
  return json(Request, request);
}

/** The request out of its JSON. */
export function decode(bytes: Uint8Array): Request {
  return Request.parse(jsonOf(bytes));
}
