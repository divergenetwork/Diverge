// Opening the scope.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Handle, Scope } from "../../../../../../wire/client/index.js";
import * as request from "../request/index.js";
import * as response from "../../server/response/index.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";

/**
 * Serve the subtree of the container the request names, and wait for
 * the provider to say it is serving.
 *
 * One frame is read: `serving`, and the `ExecuteHandle` comes back
 * holding the scope; an error is the `refused` `ExecuteError`, the
 * provider's own words. Nothing else arrives on the scope until the
 * finish — the answer to the cancel, or the container's end — which
 * the handle reads.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteHandle> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new ExecuteError("request", cause);
  }
  let scope: Scope;
  try {
    scope = await handle.sendRequest(payload);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
  const bytes = await scope.responseReceiver.next();
  if (bytes === undefined) {
    throw new ExecuteError("closed");
  }
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    throw new ExecuteError("frame", cause);
  }
  switch (envelope.kind) {
    case "response":
      break;
    case "response_finish":
      throw new ExecuteError("unanswered");
    default:
      throw new ExecuteError("misrouted");
  }
  let answer: response.Frame;
  try {
    answer = response.decode(envelope.payload);
  } catch (cause) {
    throw new ExecuteError("response", cause);
  }
  if (answer === "serving") {
    return new ExecuteHandle(handle, scope);
  }
  throw new ExecuteError("refused", undefined, answer.error);
}
