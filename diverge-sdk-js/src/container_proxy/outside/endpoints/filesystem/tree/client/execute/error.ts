// What a tree could not do before its scope was open.

/** Why a tree did not open. */
export type ExecuteErrorKind = "send" | "request";

/** A tree that could not be opened: the request would not encode, or would not send. Everything after the opening is the stream's to report. */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;

  constructor(kind: ExecuteErrorKind, cause?: unknown) {
    super(kind === "send" ? "the tree request could not be sent" : "the tree request did not encode", cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
  }
}
