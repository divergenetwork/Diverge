// The document's answer, read whole.

import type { Answered } from "../../../../../containers/client/answered.js";
import * as response from "../../../../../../../shared/containers/info/response/frame.js";

/**
 * The one frame of an info channel, whole: the document, that the
 * image ships none, an error, or that the file is too large. It has no
 * refusal: each of the four is an answer. `containers.client.answered.Info`
 * reads the same frame for a caller that wants the document or its
 * absence and takes the rest as a refusal.
 */
export const InfoFrame: Answered<response.Frame, never> = (payload) => ({ item: response.decode(payload) });
