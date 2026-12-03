// Performing a publish: opening the scope, and the publish as it is told.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../execute.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** What ends the publish short of the image: the seven refusals, and the provider's error. */
type Kinds = "not_found" | "incomplete" | "registry_unlisted" | "malformed" | "unauthorized" | "denied" | "unsupported" | "refused";

/**
 * The publish, one frame per item, in the order the provider sends
 * them: zero or more `blob` frames uploaded, then `published`, then
 * the end. A refusal and the provider's error are the last thing, as
 * an `ExecuteStreamError` of its kind — the error's value its
 * `refusal` — with nothing after it.
 */
export type ExecuteStream = base.ExecuteStream<response.Frame, Kinds>;

/** Why the stream stopped short of the image published. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The answers that end the publish as an error. */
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
 * Ask the provider to publish the image, and read what the publish says.
 * Reads nothing before returning. The provider opens no channel on a
 * publish; the one a caller opens is its cancel, which the stream let
 * go of before its finish — `close`, a loop left early — sends by
 * itself, and the provider stops the publish where it arrives.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteStream> {
  const scope = await base.open(handle, request.encode(frame));
  return new base.ExecuteStream<response.Frame, Kinds>(scope, response.decode, terminal);
}
