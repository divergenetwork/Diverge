// The 32 bytes of the proof that the caller holds the image:
// `shared.containers.oci.prove`'s response frame.

import type { Frame } from "../../../../../../../../shared/containers/oci/prove/response/frame.js";

export { type Frame, decode } from "../../../../../../../../shared/containers/oci/prove/response/frame.js";

/** The proof's length. */
const LENGTH = 32;

/** The proof, verbatim: exactly 32 bytes, no header, no tag. A proof of any other length is a `RangeError`. */
export function encode(frame: Frame): Uint8Array {
  if (frame.length !== LENGTH) {
    throw new RangeError(`a proof is ${LENGTH} bytes, not ${frame.length}`);
  }
  return frame;
}
