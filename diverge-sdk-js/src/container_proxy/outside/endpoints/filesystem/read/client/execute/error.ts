// What a read could not do before its scope was open.

/** Why a read did not open. */
export type ExecuteErrorKind = "send" | "request";

/** A read that could not be opened: the request would not encode, or would not send. Everything after the opening is the stream's to report. */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;

  constructor(kind: ExecuteErrorKind, cause?: unknown) {
    super(kind === "send" ? "the read request could not be sent" : "the read request did not encode", cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
  }
}
