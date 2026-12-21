// Stating a generation.

import type { Handle } from "../../../../wire/client/handle.js";
import * as base from "../../one_shot.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The refusal this exchange is thrown as, beside the absence of an answer. */
export type Kinds = "stale";

/**
 * A generation that was not taken: the absence of an answer, or
 * `stale` — the generation stated is less than the identity's, which
 * `refusal` is, a `Generation`. The provider ends the connection.
 */
export const ExecuteError = base.ExecuteError;
export type ExecuteError = base.ExecuteError<Kinds>;

/** Nothing for `current`, or the refusal with the identity's generation. */
const settle: base.Settle<response.Frame, void, Kinds> = (frame) => {
  if (frame === "current") {
    return { value: undefined };
  }
  return { kind: "stale", refusal: frame.stale.generation };
};

/**
 * State the generation the connection of `handle` is in, and wait for
 * the provider to take it: resolving is the provider's `current`.
 *
 * A stale one is an error: the `stale` `ExecuteError` is the
 * provider's `stale`. The identity has a connection in a greater
 * generation, which the error carries as its `refusal`, and the
 * provider ends this connection. A caller that still means to be
 * served states a greater one on its next.
 *
 * It reads one frame and leaves, as `info` does: one request, one
 * answer, no channel, and the finish that follows the answer is never
 * read. There is no timeout: a provider that never answers is waited
 * on until the connection ends, which is `closed`. A provider that
 * finishes the scope without answering does not know the request,
 * which is `unanswered`.
 */
export function execute(handle: Handle, frame: request.Frame): Promise<void> {
  return base.execute(handle, frame, request.encode, response.decode, settle);
}
