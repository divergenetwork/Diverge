// What a client's request frame carries for a FUSE serve.

import { z } from "zod";
import * as tagged_json from "../../../../tagged_json.js";

/**
 * One directory of the container, served live. Nothing but the path:
 * there is no mode, because a container has none, and nothing to leave
 * out, because the proxy leaves out of a serve what it leaves out of
 * every tree.
 */
export const Frame = z.object({
  /**
   * The subtree, as path components from the container's root — the
   * same frame of reference a `filetree` stream uses. Empty is the root
   * itself.
   */
  path: z.array(z.string()),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 6;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
