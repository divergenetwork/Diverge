// A message's fate.

import type { Answered } from "../answered.js";
import * as enqueue from "../../../../../shared/containers/enqueue/response/frame.js";

/**
 * The fate of an enqueued message, whole — delivered, or the error —
 * whenever it is known. The frame is the answer, `error` included:
 * nothing refuses an enqueue, it is only fated.
 */
export const Enqueue: Answered<enqueue.Frame, never> = (payload) => ({ item: enqueue.decode(payload) });
