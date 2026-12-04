// What a client's request frame carries for a tree.

import { z } from "zod";
import * as tagged_json from "../../../../tagged_json.js";

/**
 * Watch the container's tree, leaving these paths out.
 *
 * The server names the FUSE MOUNTS here — the ones it placed in the
 * container that the caller serves itself, so that a watch of one
 * would report the caller's own answers back to it, and every mount of
 * a volume the provider watches itself and merges into the tree it
 * sends the caller. Every other volume mount is not listed, and is in
 * the tree. `/proc`, `/sys` and `/dev` are the proxy's own and are
 * never listed. Each path is components from the container's root; an
 * empty one is dropped rather than read as the root. An ignored path
 * does not exist as far as the stream is concerned: absent from the
 * snapshot, never watched, an event under it dropped.
 */
export const Frame = z.object({
  /** The paths to leave out, each as components from the root. */
  ignore: z.array(z.array(z.string())),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 3;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
