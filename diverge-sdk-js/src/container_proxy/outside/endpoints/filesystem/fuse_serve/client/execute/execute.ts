// Opening the scope.

import type { Handle } from "../../../../../../../wire/client/handle.js";
import { first, open } from "../../../../../client/opening.js";
import * as request from "../request/frame.js";
import * as response from "../../server/response/frame.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";

/**
 * Serve the directory at the frame's `path`, as components from the
 * container's root, and wait for the proxy to say it is serving.
 *
 * One frame is read: `serving`, and the `ExecuteHandle` comes back
 * holding the scope; an error is `refused`, the proxy's own words.
 * Nothing else arrives on the scope until the finish that answers the
 * cancel, which the handle reads. The scope's inbox is let go of,
 * because the proxy opens no channel on a FUSE serve.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteHandle> {
  const opened = await open(handle, () => request.encode(frame));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  const { scope } = opened;
  scope.requestReceiver.letGo();
  const answer = await first(scope.responseReceiver);
  if ("failure" in answer) {
    scope.responseReceiver.letGo();
    throw new ExecuteError(answer.failure, answer.cause);
  }
  let served: response.Frame;
  try {
    served = response.decode(answer.payload);
  } catch (cause) {
    scope.responseReceiver.letGo();
    throw new ExecuteError("response", cause);
  }
  if (served === "serving") {
    return new ExecuteHandle(handle, scope.scope, scope.responseReceiver);
  }
  scope.responseReceiver.disarm();
  throw new ExecuteError("refused", undefined, served.error);
}
