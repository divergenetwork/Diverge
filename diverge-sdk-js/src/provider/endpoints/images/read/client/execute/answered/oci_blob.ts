// The blob answer, read.

import type { Answered } from "../../../../../containers/client/answered.js";
import * as response from "../../../../../../../shared/containers/oci/blob/response/frame.js";

/** One frame of a blob channel: a piece of the blob, verbatim. Nothing here can fail: a piece is its bytes. */
export const OciBlob: Answered<Uint8Array, never> = (payload) => ({ item: response.decode(payload) });
