// Opening a scope, and reading the first frame of its main stream.
//
// Internal: what every executor here shares before it has an answer
// of its own to read — the request sent, and the one frame that
// begins the main stream taken out of its envelope. Each endpoint
// turns the failures into its own `ExecuteError`.

import { decodeServerFrame } from "../../../wire/frame/server.js";
import type { Handle } from "../../../wire/client/handle.js";
import type { Receiver } from "../../../wire/client/receiver.js";
import type { Scope } from "../../../wire/client/scope.js";

/** Why the request did not go out: it would not encode, or the frame would not send. */
export type OpenFailure = "request" | "send";

/** Why the first frame of a main stream is not an answer. */
export type FirstFailure = "closed" | "frame" | "unanswered" | "misrouted";

/** A scope opened, or why not. */
export type Opened = { readonly scope: Scope } | { readonly failure: OpenFailure; readonly cause: unknown };

/** A response's payload, or why the frame was none. */
export type First = { readonly payload: Uint8Array } | { readonly failure: FirstFailure; readonly cause?: unknown };

/** Encode the request with `encode` and open a scope with it. */
export async function open(handle: Handle, encode: () => Uint8Array): Promise<Opened> {
  let payload: Uint8Array;
  try {
    payload = encode();
  } catch (cause) {
    return { failure: "request", cause };
  }
  try {
    return { scope: await handle.sendRequest(payload) };
  } catch (cause) {
    return { failure: "send", cause };
  }
}

/**
 * One frame of a main stream, out of its envelope: a response's
 * payload; a finish with nothing before it is `unanswered`, the
 * connection gone `closed`, and anything else a frame this end
 * cannot place.
 */
export function answer(bytes: Uint8Array | undefined): First {
  if (bytes === undefined) {
    return { failure: "closed" };
  }
  let frame;
  try {
    frame = decodeServerFrame(bytes);
  } catch (cause) {
    return { failure: "frame", cause };
  }
  switch (frame.kind) {
    case "response":
      return { payload: frame.payload };
    case "response_finish":
      return { failure: "unanswered" };
    default:
      return { failure: "misrouted" };
  }
}

/** The next frame on `receiver`, read as `answer` reads it. */
export async function first(receiver: Receiver<Uint8Array>): Promise<First> {
  return answer(await receiver.next());
}
