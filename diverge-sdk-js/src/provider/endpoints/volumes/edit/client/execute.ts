// Performing the exchange: one request, one answer.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The refusals this exchange is thrown as, beside the absence of an answer. */
export type Kinds = "insufficient_capacity" | "content_too_large" | "mode_unsupported" | "mounted" | "fuse_served" | "held" | "unsupported" | "provided" | "provider";

/**
 * Why the exchange did not succeed: the absence of an answer, or the
 * provider's refusal — `provider` carrying its error as `refusal`.
 */
export const ExecuteError = base.ExecuteError;
export type ExecuteError = base.ExecuteError<Kinds>;

/** The success's value, or the refusal's kind. */
const settle: base.Settle<response.Frame, void, Kinds> = (frame) => {
  if (frame === "edited") {
    return { value: undefined };
  }
  if (typeof frame === "string") {
    return { kind: frame as Kinds };
  }
  if ("error" in frame) {
    return { kind: "provider", refusal: frame.error };
  }
  throw new globalThis.Error("unreachable: every answer is settled");
};

/**
 * Send the request and read the provider's one answer: nothing: the size and the mode are what was asked for.
 * Every other answer is thrown as an `ExecuteError`. There is no
 * timeout: a provider that never answers is waited on until the
 * connection ends.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<void> {
  return base.execute(handle, frame, request.encode, response.decode, settle);
}
