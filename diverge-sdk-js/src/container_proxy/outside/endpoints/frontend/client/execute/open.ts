// Opening a frontend request's scope, or an API request's.
//
// Internal to the two endpoints: an API request is a frontend request
// beneath another prefix and under another tag, so everything but its
// opening payload is this one's.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { open as opening } from "../../../../client/opening.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";
import { ExecuteStream } from "./execute_stream.js";

/** Open the scope `encode` writes the request of: the answer as a stream, and the handle that writes. */
export async function open(handle: Handle, encode: () => Uint8Array): Promise<[ExecuteStream, ExecuteHandle]> {
  const opened = await opening(handle, encode);
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  opened.scope.requestReceiver.letGo();
  return [new ExecuteStream(opened.scope.responseReceiver), new ExecuteHandle(handle, opened.scope.scope)];
}
