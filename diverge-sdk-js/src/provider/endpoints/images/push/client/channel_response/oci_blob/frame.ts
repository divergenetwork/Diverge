// What a client's response frame carries on a blob channel.

import type * as blob from "../../../../../../../shared/containers/oci/blob/response/frame.js";

export { decode } from "../../../../../../../shared/containers/oci/blob/response/frame.js";

/** One piece of a blob of the image being pushed: `shared.containers.oci.blob.response.Frame`, here because this scope's answer lives here. */
export type Frame = blob.Frame;

/** The piece, as it is: no tag and no length, since the channel's finish ends the blob. */
export function encode(frame: Frame): Uint8Array {
  return frame;
}
