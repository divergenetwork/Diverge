// Performing a build: opening the scope, and the build as it is told.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../execute.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** What ends the build short of the image: the four refusals, and the provider's error. */
type Kinds = "insufficient_capacity" | "context_held" | "unsupported" | "platform_unsupported" | "refused";

/**
 * The build, one frame per item, in the order the provider sends
 * them: zero or more `output` lines, then `built` or `exists`, then
 * the end. A refusal and the provider's error are the last thing, as
 * an `ExecuteStreamError` of its kind — the error's value its
 * `refusal` — with nothing after it.
 */
export type ExecuteStream = base.ExecuteStream<response.Frame, Kinds>;

/** Why the stream stopped short of the image built. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The answers that end the build as an error. */
function terminal(frame: response.Frame) {
  if (typeof frame === "string") {
    return { kind: frame } as const;
  }
  if ("error" in frame) {
    return { kind: "refused", refusal: frame.error } as const;
  }
  return undefined;
}

/**
 * Ask the provider to build the image, and read what the build says.
 * Reads nothing before returning. The provider opens no channel on a
 * build; the one a caller opens is its cancel, which the stream let
 * go of before its finish — `close`, a loop left early — sends by
 * itself, and the provider stops the build where it arrives.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteStream> {
  const scope = await base.open(handle, request.encode(frame));
  return new base.ExecuteStream<response.Frame, Kinds>(scope, response.decode, terminal);
}
