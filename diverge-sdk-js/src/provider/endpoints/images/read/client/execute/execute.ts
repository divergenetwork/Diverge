// Opening the scope, and reading whether it is held.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Handle, Scope } from "../../../../../../wire/client/index.js";
import * as request from "../request/index.js";
import * as response from "../../server/response/index.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";

/**
 * Open a read scope of the one image `frame` names on `handle`, read
 * the provider's answer, and hold the scope where it is held.
 *
 * The first frame on the main stream answers the request: `held` is
 * the `ExecuteHandle`, every ask on it answered on its own channel;
 * `not_found`, `unsupported` and the provider's error are the
 * `ExecuteError` of those kinds, the scope finishing behind them with
 * no ask answered; a finish before any answer is `unanswered`. The
 * provider opens no channel on a read scope. There is no timeout: a
 * provider that never answers is waited on until the connection ends.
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
  scope.requestReceiver.letGo();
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
  if (typeof answer === "string") {
    throw new ExecuteError(answer);
  }
  if ("held" in answer) {
    return new ExecuteHandle(handle, scope, answer.held.platforms);
  }
  throw new ExecuteError("provider", undefined, answer.error);
}
