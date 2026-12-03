// What a send can fail with.

import type { Ended } from "../credit.js";

/** Why a frame could not be sent. */
export type SendErrorKind = "connection" | "scope";

/**
 * The write failed — the socket is closed or refused the message,
 * and a socket that has errored is done, so this is a reason to stop
 * rather than retry; or the reading half is gone with it, which is the
 * same news from the other end — or the scope a channel was asked on
 * is not open: a scope ends when its finish arrives, or when this end
 * sent its cancel, and that can happen between reading the last
 * response and asking for a channel, so it is an answer rather than a
 * bug. The Rust's three kinds are two here: its `Router` is this
 * package's `connection`, as the proxy's refusal names it too.
 */
export class SendError extends Error {
  /** Which. */
  readonly kind: SendErrorKind;

  constructor(kind: SendErrorKind, cause?: unknown) {
    super(kind === "connection" ? "the frame could not be written" : "the scope is not open", cause === undefined ? undefined : { cause });
    this.name = "SendError";
    this.kind = kind;
  }

  /** A window's ending, as a send's: the scope's, or the connection's. */
  static ended(ended: Ended): SendError {
    return new SendError(ended === "connection" ? "connection" : "scope");
  }
}
