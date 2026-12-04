// What a client's request frame carries for a FUSE mount.

import { z } from "zod";
import { Kind } from "../../../../../../../shared/containers/fuse/entry.js";
import * as tagged_json from "../../../../tagged_json.js";

/**
 * Make one FUSE mount, as the container request named it: one
 * `FuseMount` of the request, with which list it was on made explicit
 * as the `kind`. The path is components from the container's root,
 * never empty, no component empty or `.` or `..`.
 *
 * The id stays with the server. A `FuseMount` carries the caller's id
 * for the mount, and this does not: the scope this opens IS the
 * mount, every ask the mount makes rides it, and the server — which
 * relays each ask to the caller as the provider protocol's own — knows
 * the scope by the id and puts it back. A container cannot name a
 * mount the caller did not make, because it never holds an id at all.
 */
export const Frame = z.object({
  /** Where the mount goes, as components from the container's root. */
  path: z.array(z.string()),
  /** One regular file, or a directory tree. */
  kind: Kind,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 2;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
