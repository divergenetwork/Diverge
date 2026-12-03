// Why a FUSE serve was not held, and why an ask on one has no answer.

import type { Error as Refusal } from "../../../../../../shared/error.js";
import type { VolumeMode } from "../../../../../../shared/containers/response/volume_mode.js";

/** Why a FUSE serve was not held. */
export type ExecuteErrorKind =
  | "send"
  | "request"
  | "closed"
  | "frame"
  | "unanswered"
  | "misrouted"
  | "response"
  | "mounted"
  | "fuse_served"
  | "held"
  | "volume_mode"
  | "unsupported"
  | "refused";

/**
 * A FUSE serve that was not held: the machinery failing as a
 * one-answer exchange's can, or the provider's answer that is not
 * `serving` — `volume_mode` carrying the refusal, the name and the
 * mode the volume is in, and `refused` the provider's error, each as
 * `refusal`.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The mode refusal, on `volume_mode`; the provider's error, on `refused`. */
  readonly refusal: VolumeMode | Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: VolumeMode | Refusal) {
    super(`the volume FUSE serve was not held: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/** Why an ask has no answer. */
export type AskErrorKind = "encode" | "send" | "unserved" | "closed";

/**
 * An ask that has no answer: the ask did not encode — a path too long
 * for its prefix; it could not be sent — the scope, or the connection,
 * is gone; the provider finished the channel with nothing before the
 * finish — it could not serve the ask; or the connection went away
 * with the ask open.
 */
export class AskError extends Error {
  /** Which. */
  readonly kind: AskErrorKind;

  constructor(kind: AskErrorKind, cause?: unknown) {
    super(`the ask has no answer: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "AskError";
    this.kind = kind;
  }
}
