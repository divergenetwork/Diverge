// What a write could not do.

import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** Why a write did not land. */
export type ExecuteErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "refused" | "content";

/**
 * A write that did not happen, or was not answered. `refused` is the
 * proxy's own answer — the file did not land, and nothing partial did
 * — carried as `refusal`; `content` is the content ending in an error
 * before it was all sent, carried as `refusal` too: the write is
 * abandoned, and the proxy discards what it wrote. The rest are this
 * end's: the request that would not encode or send, the connection
 * gone, a finish with nothing before it (`unanswered`), a frame this
 * end cannot place, an answer it cannot read.
 */
export class ExecuteError extends globalThis.Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The proxy's words on `refused`; the content's error on `content`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the write did not land: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}
