// What a client's response frame carries on a prove channel.

import type * as prove from "../../../../../../../shared/containers/oci/prove/response/frame.js";

export { decode } from "../../../../../../../shared/containers/oci/prove/response/frame.js";

/** The 32 bytes of the proof that the caller holds the image being pushed: `shared.containers.oci.prove.response.Frame`, here because this scope's answer lives here. */
export type Frame = prove.Frame;

/** The 32 bytes, as they are. */
export function encode(frame: Frame): Uint8Array {
  return frame;
}
