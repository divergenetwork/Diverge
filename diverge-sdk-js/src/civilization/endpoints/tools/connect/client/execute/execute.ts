// Opening the scope and reading the one answer.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Handle, Scope } from "../../../../../../wire/client/index.js";
import * as request from "../request/index.js";
import * as response from "../../server/response/index.js";
import { Asks, refuse } from "./asks.js";
import { ExecuteHandle } from "./execute_handle.js";

/** Why a connect did not hand back a handle. */
export type ConnectErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "not_found" | "not_attached" | "forbidden" | "civilization";

/**
 * A connect that did not connect: the machinery failing as a
 * one-answer exchange's can, or the civilization's answer that is not
 * `connected` — no tool is the one named, the agent named does not
 * have it attached, forbidden, or the civilization's failure, whose value
 * is the `cause`. The last four are what the civilization said; the rest,
 * the absence of an answer.
 */
export class ConnectError extends Error {
  /** Which. */
  readonly kind: ConnectErrorKind;

  constructor(kind: ConnectErrorKind, cause?: unknown) {
    super(`the connect did not connect: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ConnectError";
    this.kind = kind;
  }
}

/**
 * Open a connect on `handle` and read the civilization's one answer: the
 * `ExecuteHandle` when the tool is connected — holding what the
 * civilization told of the tool, its image, its template and its server's
 * name — else the `ConnectError` saying why not.
 *
 * What the civilization asks on the connect is answered here, on a task of
 * its own, as a caller that serves no message answers it: every
 * message `not_connected`, every cancel nothing. So a connect made by
 * hand takes no message, and the civilization's asks never go untaken. A
 * caller that delivers the messages to the agent the connect is for
 * uses `executeAttended`.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteHandle> {
  const [tool, asks] = await executeAttended(handle, frame);
  void refuse(asks);
  return tool;
}

/**
 * Open a connect as `execute` does, and hand back beside the tool
 * everything the civilization asks on it — `Asks` — for the caller to
 * serve: the messages the tool sends the agent the connect is held
 * for, and their cancels. The caller takes each ask as it comes, as
 * the rules of `Asks` state.
 */
export async function executeAttended(handle: Handle, frame: request.Frame): Promise<[ExecuteHandle, Asks]> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new ConnectError("request", cause);
  }
  let scope: Scope;
  try {
    scope = await handle.sendRequest(payload);
  } catch (cause) {
    throw new ConnectError("send", cause);
  }
  const bytes = await scope.responseReceiver.next();
  if (bytes === undefined) {
    throw new ConnectError("closed");
  }
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    throw new ConnectError("frame", cause);
  }
  switch (envelope.kind) {
    case "response":
      break;
    case "response_finish":
      throw new ConnectError("unanswered");
    default:
      throw new ConnectError("misrouted");
  }
  let answer: response.Frame;
  try {
    answer = response.decode(envelope.payload);
  } catch (cause) {
    throw new ConnectError("response", cause);
  }
  if (typeof answer === "string") {
    throw new ConnectError(answer);
  }
  if ("error" in answer) {
    throw new ConnectError("civilization", answer.error);
  }
  const asks = new Asks(scope.requestReceiver, handle, scope.scope);
  return [new ExecuteHandle(handle, scope, answer.connected), asks];
}
