// What a read scope could not do before it was answered held.

import type { Error as Refusal } from "../../../../../../shared/error.js";

/** Why a read scope was not held. */
export type ExecuteErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "not_found" | "unsupported" | "provider";

/**
 * A read scope that did not come to be held: the request not going
 * out or not encoding; the connection ending first; a frame that
 * would not read; the scope finishing with no answer; a frame routed
 * here by mistake; an answer that did not parse — or the provider's
 * own answer that is not `held`: `not_found`, `unsupported`, or its
 * error, carried as `refusal`. The last three are what the provider
 * said; the rest, the absence of an answer.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's error, on `provider`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the image read scope was not held: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}
