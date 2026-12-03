// Opening an exposure.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Error as Refusal } from "../../../../../../shared/error.js";
import * as response from "../../server/response/index.js";
import * as request from "../request/index.js";
import { Exposing } from "./exposing.js";

/** Why an exposure never opened. */
export type ExecuteErrorKind =
  | "request"
  | "send"
  | "closed"
  | "frame"
  | "unanswered"
  | "misrouted"
  | "response"
  | "provider"
  | "unsupported"
  | "already_exposed";

/**
 * An exposure that never opened: the request would not encode, or
 * never went out; the connection ended first; a frame that could not
 * be read; the scope finished with no answer; a frame that does not
 * belong on the main stream; an answer that did not parse; the
 * provider's refusal in its own words, `{"kind":"invalid"}`, carried
 * as `refusal`; or one of the two defined refusals.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's error, on `provider`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the exposure did not open: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/**
 * Expose `frame`'s path through the provider. The request goes out,
 * and the scope's first frame decides: `exposed`, one of the three
 * refusals, or a finish with nothing before it. On `exposed` what
 * comes back is the `Exposing`: the scope, held, yielding every
 * request the provider forwards.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<Exposing> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new ExecuteError("request", cause);
  }
  let scope;
  try {
    scope = await handle.sendRequest(payload);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
  const fail = (error: ExecuteError): ExecuteError => {
    scope.responseReceiver.letGo();
    scope.requestReceiver.letGo();
    return error;
  };
  const bytes = await scope.responseReceiver.next();
  if (bytes === undefined) {
    throw fail(new ExecuteError("closed"));
  }
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    throw fail(new ExecuteError("frame", cause));
  }
  if (envelope.kind === "response_finish") {
    throw fail(new ExecuteError("unanswered"));
  }
  if (envelope.kind !== "response") {
    throw fail(new ExecuteError("misrouted"));
  }
  let answer: response.Frame;
  try {
    answer = response.decode(envelope.payload);
  } catch (cause) {
    throw fail(new ExecuteError("response", cause));
  }
  if (answer === "unsupported" || answer === "already_exposed") {
    throw fail(new ExecuteError(answer));
  }
  if (answer !== "exposed") {
    throw fail(new ExecuteError("provider", undefined, answer.error));
  }
  return new Exposing(handle, scope.scope, scope.responseReceiver, scope.requestReceiver);
}
