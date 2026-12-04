// What a client's request frame carries for a container FUSE serve.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";

/**
 * Serve a subtree of a running container: answer the FUSE asks the
 * caller opens on the scope from the container's own filesystem.
 *
 * An id, and the same access model as a connect: the id is the one
 * the container's run answered with, a capability the provider minted
 * and nobody can guess. A caller names only a container it is
 * running: an id under which nothing runs, and an id whose runner the
 * caller is not, are refused alike.
 *
 * A path, as components: the subtree is named as path components from
 * the container's root — empty is the root itself. Each component is
 * a name: not empty, not `.` or `..`, holding no `/` and no NUL. A
 * path that is not a directory of the container, or that lies under
 * `/proc`, `/sys` or `/dev`, is the FUSE serve refused.
 */
export const Frame = z.object({
  /** Which container, by the id its run answered with. */
  id: z.string(),
  /** The subtree, as components from the container's root; empty for the root. */
  path: z.array(z.string()),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the provider's scope-opening requests. */
const TAG = 2;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}

/** A frame out of its bytes: a tag naming some other request is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return Frame.parse(jsonOf(rest));
}
