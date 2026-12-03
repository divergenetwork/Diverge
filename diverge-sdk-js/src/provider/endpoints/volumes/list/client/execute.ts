// Performing the exchange: one request, a listing kept open.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../execute.js";
import * as channel_request from "./channel_request/index.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The answers that end a listing as an error. */
export type Kinds = "unsupported" | "already_open" | "refused";

/**
 * The listing: each volume added, then `listed`, then every change,
 * until the finish. `unsupported` (the provider keeps no volumes),
 * `already_open` (this connection has a listing open already) and the
 * provider's `error` end it as an `ExecuteStreamError`.
 */
export type ExecuteStream = base.ExecuteStream<response.Frame, Kinds>;

/** Why a listing ended other than by its finish. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The listing's cancel: the provider stops listing and finishes the scope. */
export class Cancel extends base.Cancel {
  constructor(handle: Handle, scope: number) {
    super(handle, scope, channel_request.encode("cancel"));
  }
}

/** Which answers end the stream. */
const terminal: base.Terminal<response.Frame, Kinds> = (frame) => {
  if (frame === "unsupported") {
    return { kind: "unsupported" };
  }
  if (frame === "already_open") {
    return { kind: "already_open" };
  }
  if (typeof frame === "object" && "error" in frame) {
    return { kind: "refused", refusal: frame.error };
  }
  return undefined;
};

/**
 * Send the request and hand back the listing and the cancel that ends
 * it. Failing to send is the `send` `OpenError`.
 */
export async function execute(handle: Handle, frame: request.Frame = null): Promise<[ExecuteStream, Cancel]> {
  const scope = await base.open(handle, request.encode(frame));
  return [new base.ExecuteStream(scope, response.decode, terminal), new Cancel(handle, scope.scope)];
}
