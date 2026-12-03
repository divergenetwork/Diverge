// Asking and reading the answer, in one call.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as one_shot from "../../../../../daemon/client/one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/**
 * A merge that left the image in the caller's Store: made by this
 * merge, or owned already, by its digest — the two answers that are
 * the image there. `outcome` reads one out of a response frame.
 */
export type Outcome =
  /** The image was made by this merge. */
  | { readonly merged: response.Merged }
  /** The caller owned the digest already, and nothing was added. */
  | { readonly exists: string };

/** The `Outcome` a frame is, or `null` for a refusal or the provider's error. */
export function outcome(frame: response.Frame): Outcome | null {
  if (typeof frame === "object" && ("merged" in frame || "exists" in frame)) {
    return frame;
  }
  return null;
}

/**
 * Merge the platforms named into one new image, and read the
 * provider's one answer, whichever it is, as the response frame:
 * `outcome` tells the image there from a refusal. The absence of an
 * answer is a `OneShotError`.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<response.Frame> {
  return one_shot.execute(handle, frame, request.encode, response.decode);
}
