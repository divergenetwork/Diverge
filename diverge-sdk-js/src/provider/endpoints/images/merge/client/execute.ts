// Asking and reading the answer, in one call.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../one_shot.js";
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

/** The refusals this exchange is thrown as, beside the absence of an answer. */
export type Kinds = "not_found" | "platform_not_held" | "platform_repeated" | "insufficient_capacity" | "unsupported" | "provider";

/**
 * Why the exchange did not succeed: the absence of an answer, or the
 * provider's refusal — `provider` carrying its error as `refusal`.
 */
export const ExecuteError = base.ExecuteError;
export type ExecuteError = base.ExecuteError<Kinds>;

/** The success's value, or the refusal's kind. */
const settle: base.Settle<response.Frame, Outcome, Kinds> = (frame) => {
  const image = outcome(frame);
  if (image !== null) {
    return { value: image };
  }
  if (typeof frame === "string") {
    return { kind: frame as Kinds };
  }
  return { kind: "provider", refusal: (frame as { readonly error: unknown }).error };
};

/**
 * Merge the platforms named into one new image: the `Outcome`, the
 * image made or the digest owned already. Every other answer is
 * thrown as an `ExecuteError`, its kind the refusal's, or `provider`
 * carrying the provider's error.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<Outcome> {
  return base.execute(handle, frame, request.encode, response.decode, settle);
}
