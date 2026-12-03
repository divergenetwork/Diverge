// The prove answer, read.

import type { Answered } from "../../../../../containers/client/answered.js";
import * as response from "../../../../../../../shared/containers/oci/prove/response/frame.js";

/** The one frame of a prove channel: the 32 bytes of the proof. A frame of any other length does not parse. */
export const OciProve: Answered<Uint8Array, never> = (payload) => ({ item: response.decode(payload) });
