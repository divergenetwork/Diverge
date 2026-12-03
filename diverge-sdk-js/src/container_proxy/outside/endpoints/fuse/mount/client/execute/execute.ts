// Opening the scope, and hearing that the mount is made.

import type { Handle } from "../../../../../../../wire/client/handle.js";
import { Asks } from "../../../../../client/asks.js";
import { first, open } from "../../../../../client/opening.js";
import * as request from "../request/frame.js";
import * as channel_request from "../../server/channel_request/frame.js";
import * as response from "../../server/response/frame.js";
import { fromFrame, type Ask } from "./ask.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";

/**
 * Make one FUSE mount at the frame's path, of its kind, and wait for
 * the proxy to say it is made.
 *
 * Reads exactly one frame off the main stream before returning,
 * because a mount is complete before the server goes on to the next
 * step: the mount made and the scope open for its life; or `refused`,
 * the proxy's own words for why not; a finish first is `unanswered`.
 * What comes back is the handle and the asks the mount will make.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<[ExecuteHandle, Asks<Ask>]> {
  const opened = await open(handle, () => request.encode(frame));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  const { scope } = opened;
  const answer = await first(scope.responseReceiver);
  let made: response.Frame | undefined;
  let failure: ExecuteError | undefined;
  if ("failure" in answer) {
    failure = new ExecuteError(answer.failure, answer.cause);
  } else {
    try {
      made = response.decode(answer.payload);
    } catch (cause) {
      failure = new ExecuteError("response", cause);
    }
  }
  if (made === "ok") {
    return [new ExecuteHandle(handle, scope.scope), new Asks(scope.requestReceiver, decodeAsk)];
  }
  scope.requestReceiver.letGo();
  scope.responseReceiver.letGo();
  if (made === "read_only") {
    // A mount is not a mutation of anything a volume keeps; a proxy
    // that says so has misspoken, and the mount is not made.
    throw new ExecuteError("refused", undefined, "read-only");
  }
  if (made !== undefined) {
    throw new ExecuteError("refused", undefined, made.error);
  }
  throw failure ?? new ExecuteError("response");
}

/** The mount's asks, decoded into their owned form. */
function decodeAsk(payload: Uint8Array): Ask | undefined {
  try {
    return fromFrame(channel_request.decode(payload));
  } catch {
    return undefined;
  }
}
