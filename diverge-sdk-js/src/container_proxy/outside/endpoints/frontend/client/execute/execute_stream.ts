// A frontend request's answer, as a stream.

import type { Receiver } from "../../../../../../wire/client/receiver.js";
import { MainStream, type StreamFailure } from "../../../../client/main_stream.js";
import * as response from "../../server/response/frame.js";

/** Why the stream stopped without its finish. */
export type ExecuteStreamErrorKind = Exclude<StreamFailure, "refused">;

/**
 * A frontend request's stream that stopped without its finish: the connection
 * ended with the scope open — the container stopped (`closed`); what
 * came back was not a frame (`frame`); a frame that does not belong on
 * a main stream (`misrouted`); or a frame of the frontend request's stream did
 * not decode (`response`).
 */
export class ExecuteStreamError extends Error {
  /** Which. */
  readonly kind: ExecuteStreamErrorKind;

  constructor(kind: ExecuteStreamErrorKind, cause?: unknown) {
    super(`the frontend stream stopped: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteStreamError";
    this.kind = kind;
  }
}

/**
 * The answer's frames, in order, as `shared.containers.frontend` states
 * them, an `error` among them; it ends at the scope's finish. A scope
 * that is not read stalls the response it reads, and letting go of it
 * before its finish sends the cancel, which drops the request.
 */
export class ExecuteStream extends MainStream<response.Owned, never, ExecuteStreamError> {
  constructor(receiver: Receiver<Uint8Array>) {
    super(
      receiver,
      (payload) => ({ item: response.decode(payload) }),
      (kind, cause) => new ExecuteStreamError(kind as ExecuteStreamErrorKind, cause),
    );
  }
}
