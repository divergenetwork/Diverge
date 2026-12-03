// The 32 bytes of the proof that the caller holds the image.

import { DecodeError } from "../../../../../../../../wire/decode.js";
import type { Frame } from "../../../../../../../../shared/containers/oci/prove/response/frame.js";

/**
 * The 32 bytes of the proof that the caller holds the image. See
 * `shared.containers.oci.prove.response.Frame`, the shared frame,
 * under this scope's path.
 */
export type { Frame } from "../../../../../../../../shared/containers/oci/prove/response/frame.js";
export { decode } from "../../../../../../../../shared/containers/oci/prove/response/frame.js";

/** The proof's bytes, verbatim; anything but 32 of them is the `body` error. */
export function encode(frame: Frame): Uint8Array {
  if (frame.length !== 32) {
    throw new DecodeError("body");
  }
  return frame;
}
