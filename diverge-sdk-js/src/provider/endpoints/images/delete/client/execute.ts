// Asking and reading the answer, in one call.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as one_shot from "../../../../../daemon/client/one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/**
 * Destroy an image, or the platforms named of it, and read the provider's one answer, whichever it
 * is — `deleted`, `in_use`, `platform_not_held`, `unsupported`, or the provider's error — as the
 * response frame. The absence of an answer is a `OneShotError`. The
 * finish that follows is not waited for.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<response.Frame> {
  return one_shot.execute(handle, frame, request.encode, response.decode);
}
