// One chunk of a blob the caller holds.

import type { Frame } from "../../../../../../../../shared/containers/oci/blob/response/frame.js";

/**
 * One chunk of a blob the caller holds. See
 * `shared.containers.oci.blob.response.Frame`, the shared frame, under
 * this scope's path.
 */
export type { Frame } from "../../../../../../../../shared/containers/oci/blob/response/frame.js";
export { decode } from "../../../../../../../../shared/containers/oci/blob/response/frame.js";

/** The piece's bytes, verbatim: no header, no tag. */
export function encode(frame: Frame): Uint8Array {
  return frame;
}
