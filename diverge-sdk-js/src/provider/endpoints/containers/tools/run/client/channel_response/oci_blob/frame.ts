// One chunk of a blob the caller holds: `shared.containers.oci.blob`'s
// response frame.

import type { Frame } from "../../../../../../../../shared/containers/oci/blob/response/frame.js";

export { type Frame, decode } from "../../../../../../../../shared/containers/oci/blob/response/frame.js";

/** The piece, verbatim: no header, no tag. */
export function encode(frame: Frame): Uint8Array {
  return frame;
}
