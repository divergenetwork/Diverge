// The tree and its frames as JSON, tagged.
//
// On the wire a filetree is postcard, which knows a variant by its
// index and nothing else. For a client that prints what it reads the
// same data is written tagged: every object carries `type`, snake
// case, beside its members. Here the schemas `Frame` and `Node` already
// state that form, so the JSON shapes are those, and the serializers
// are the values as they are.

import type { Frame } from "./frame.js";
import type { Node } from "./node.js";

/** A frame as JSON: `type` is `snapshot`, `inserted`, `modified` or `removed`, the members the frame's own, nodes as `NodeJson`. */
export { Frame as FrameJson } from "./frame.js";

/** A node as JSON: `type` is `file`, `directory` or `symlink`, the members the node's own, a directory's children as these. */
export { Node as NodeJson } from "./node.js";

/** A frame as JSON writes it. */
export function frame(value: Frame): Frame {
  return value;
}

/** Nodes as JSON writes them. */
export function nodes(value: readonly Node[]): readonly Node[] {
  return value;
}
