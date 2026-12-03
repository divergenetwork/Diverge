// Performing the exchange: one request, one answer.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The refusals this exchange is thrown as, beside the absence of an answer. */
export type Kinds = "in_use" | "platform_not_held" | "unsupported" | "provider";

/**
 * Why the exchange did not succeed: the absence of an answer, or the
 * provider's refusal — `provider` carrying its error as `refusal`.
 */
export const ExecuteError = base.ExecuteError;
export type ExecuteError = base.ExecuteError<Kinds>;

/** The success's value, or the refusal's kind. */
const settle: base.Settle<response.Frame, void, Kinds> = (frame) => {
  if (frame === "deleted") {
    return { value: undefined };
  }
  if (typeof frame === "string") {
    return { kind: frame as Kinds };
  }
  return { kind: "provider", refusal: frame.error };
};

/**
 * Destroy an image, or the platforms named of it. Resolves once it
 * is deleted; every other answer is thrown as an `ExecuteError` —
 * `in_use`, `platform_not_held`, `unsupported`, or the provider's
 * error as `provider`.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<void> {
  return base.execute(handle, frame, request.encode, response.decode, settle);
}
