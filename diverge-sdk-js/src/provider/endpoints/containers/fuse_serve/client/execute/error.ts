// What a container FUSE serve could not do.

import type { Error as Refusal } from "../../../../../../shared/error.js";

/** Why a container FUSE serve did not open. */
export type ExecuteErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "refused";

/**
 * A container FUSE serve that did not open, or was not answered: the
 * request not sent or not serialized; the connection gone before the
 * answer; a frame that would not decode; the scope finished with
 * nothing before the finish — the provider could not serve it; a frame
 * that cannot be the first on a main stream; an answer that did not
 * decode; or `refused`, the provider's own words, carried as
 * `refusal`: no container of the caller's runs under the id, the path
 * is not a directory of it, or the proxy would not serve it.
 */
export class ExecuteError extends globalThis.Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's refusal, on `refused`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the container FUSE serve did not open: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/** Why an ask was not answered. */
export type AskErrorKind = "encode" | "send" | "unserved" | "closed";

/**
 * An ask that was not answered: it did not encode — a path too long
 * for its prefix; it could not be sent — the scope, or the connection,
 * is gone; the provider finished the channel with nothing before the
 * finish — it could not serve the ask; or the connection went away
 * with the ask open.
 */
export class AskError extends globalThis.Error {
  /** Which. */
  readonly kind: AskErrorKind;

  constructor(kind: AskErrorKind, cause?: unknown) {
    super(`the container FUSE serve ask was not answered: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "AskError";
    this.kind = kind;
  }
}
