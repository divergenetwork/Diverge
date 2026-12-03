// How much a container is using.

import type { Answered } from "../answered.js";
import * as usage from "../../../../../shared/containers/usage/response/frame.js";

/**
 * The provider's one answer to a container's memory or disk asked
 * for, whole — the count, unsupported, or why it could not be taken.
 * The frame is the answer: nothing refuses the ask apart from what it
 * says.
 */
export const Usage: Answered<usage.Frame, never> = (payload) => ({ item: usage.decode(payload) });
