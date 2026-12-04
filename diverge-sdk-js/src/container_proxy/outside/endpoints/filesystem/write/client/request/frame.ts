// What a client's request frame carries for a write.

import { z } from "zod";
import * as tagged_json from "../../../../tagged_json.js";

/**
 * One file, written into the container. No length and no mode: the
 * content travels on the channel the proxy opens — see `write` for why
 * it goes that direction — and what the file looks like on disk is the
 * container's business.
 */
export const Frame = z.object({
  /**
   * The destination, as path components from the container's root —
   * the same frame of reference a `filetree` stream uses. Components
   * rather than a joined string: a path is a sequence, and joining it
   * would invent a separator that then has to be escaped out of names
   * containing it.
   */
  path: z.array(z.string()),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 5;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
