// Opening the scope, and reading whether the volume is served.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Handle, Scope } from "../../../../../../wire/client/index.js";
import * as request from "../request/index.js";
import * as response from "../../server/response/index.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";

/**
 * Open a FUSE serve of the volume `frame` names and read the
 * provider's answer: the `ExecuteHandle` when it is serving, every ask
 * on it answered on its own channel, else the `ExecuteError` saying
 * why not. There is no timeout: a provider that never answers is
 * waited on until the connection ends.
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
  if (typeof answer === "string") {
    throw new ExecuteError(answer);
  }
  if ("volume_mode" in answer) {
    throw new ExecuteError("volume_mode", undefined, answer.volume_mode);
  }
  throw new ExecuteError("refused", undefined, answer.error);
}
