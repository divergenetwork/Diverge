// Performing the exchange: one request, one answer.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The refusals this exchange is thrown as, beside the absence of an answer. */
export type Kinds = "unsupported" | "provider";

/**
 * Why the exchange did not succeed: the absence of an answer, or the
 * provider's refusal — `provider` carrying its error as `refusal`.
 */
export const ExecuteError = base.ExecuteError;
export type ExecuteError = base.ExecuteError<Kinds>;

/** The success's value, or the refusal's kind. */
const settle: base.Settle<response.Frame, response.Stat, Kinds> = (frame) => {
  if (typeof frame === "object" && "stat" in frame) {
    return { value: frame.stat };
  }
  if (typeof frame === "string") {
    return { kind: frame as Kinds };
  }
  return { kind: "provider", refusal: frame.error };
};

/**
 * Examine an image in the caller's Store: its stat. Every other
 * answer is thrown as an `ExecuteError` — `unsupported`, a provider
 * with no Store; `provider`, its error. There is no timeout: a
 * provider that never answers is waited on until the connection ends.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<response.Stat> {
  return base.execute(handle, frame, request.encode, response.decode, settle);
}
