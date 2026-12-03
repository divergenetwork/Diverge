// Performing an image listing: opening the scope, the stream of what
// the provider sends, and the cancel that ends it.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../execute.js";
import * as channel_request from "./channel_request/index.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** What ends the listing as an error: no Store, a listing open already, or the provider's error. */
type Kinds = "unsupported" | "already_open" | "refused";

/**
 * The listing, one frame per item: every image `added`, `listed`,
 * then every change, until the finish. `unsupported`,
 * `already_open` and the provider's `error` end it as an
 * `ExecuteStreamError` of those kinds, the error's value its
 * `refusal`.
 */
export type ExecuteStream = base.ExecuteStream<response.Frame, Kinds>;

/** Why the stream stopped short of the caller's cancel. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The listing's cancel: `cancel`, one byte, on the scope. The provider finishes the scope where it arrives. */
export class Cancel extends base.Cancel {
  constructor(handle: Handle, scope: number) {
    super(handle, scope, channel_request.encode("cancel"));
  }
}

/** The answers that end the listing as an error. */
function terminal(frame: response.Frame) {
  if (frame === "unsupported" || frame === "already_open") {
    return { kind: frame } as const;
  }
  if (typeof frame === "object" && "error" in frame) {
    return { kind: "refused", refusal: frame.error } as const;
  }
  return undefined;
}

/**
 * Open the listing and hand back its stream and its cancel. Reads
 * nothing before returning; the provider opens no channel on a
 * listing, so the scope's channel requests are read by nobody.
 */
export async function execute(handle: Handle, frame: request.Frame = null): Promise<[ExecuteStream, Cancel]> {
  const scope = await base.open(handle, request.encode(frame));
  return [new base.ExecuteStream<response.Frame, Kinds>(scope, response.decode, terminal), new Cancel(handle, scope.scope)];
}
