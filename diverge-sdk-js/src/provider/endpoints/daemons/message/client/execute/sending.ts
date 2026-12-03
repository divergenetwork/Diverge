// A message sent, its answer not yet come.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Receiver } from "../../../../../../wire/client/receiver.js";
import * as response from "../../server/response/index.js";
import type { Cancel } from "./cancel.js";

/** Why a message's answer could not be read. */
export type WaitErrorKind = "closed" | "frame" | "misrouted" | "response";

/**
 * The connection ended before the answer or the finish; a frame that
 * could not be read; a frame that does not belong on a main stream;
 * or an answer that did not parse.
 */
export class WaitError extends Error {
  /** Which. */
  readonly kind: WaitErrorKind;

  constructor(kind: WaitErrorKind, cause?: unknown) {
    super(`the message's answer was not read: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "WaitError";
    this.kind = kind;
  }
}

/**
 * A message sent and not yet answered: `wait` reads its one answer,
 * or the finish with none before it; `cancel` ends the scope where it
 * arrives — a message still queued is taken back out, one the
 * receiver has is the receiver's, and nothing says which.
 */
export class Sending {
  readonly #cancel: Cancel;
  readonly #receiver: Receiver<Uint8Array>;

  constructor(cancel: Cancel, receiver: Receiver<Uint8Array>) {
    this.#cancel = cancel;
    this.#receiver = receiver;
  }

  /** The scope's cancel. */
  cancel(): Cancel {
    return this.#cancel;
  }

  /**
   * The one answer, or `null` for a finish with none before it — a
   * cancel, or a request not served. The finish after an answer is
   * taken and let go of.
   */
  async wait(): Promise<response.Frame | null> {
    const bytes = await this.#receiver.next();
    this.#receiver.disarm();
    if (bytes === undefined) {
      throw new WaitError("closed");
    }
    let frame;
    try {
      frame = decodeServerFrame(bytes);
    } catch (cause) {
      throw new WaitError("frame", cause);
    }
    switch (frame.kind) {
      case "response":
        try {
          return response.decode(frame.payload);
        } catch (cause) {
          throw new WaitError("response", cause);
        }
      case "response_finish":
        return null;
      default:
        throw new WaitError("misrouted");
    }
  }
}
