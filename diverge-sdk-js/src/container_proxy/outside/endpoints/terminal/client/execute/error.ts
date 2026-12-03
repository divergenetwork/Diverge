// Why a terminal did not open.

/** Why the request did not go out. */
export type ExecuteErrorKind = "send" | "request";

/** The request did not go out: the wire did not take it, or it did not encode. */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;

  constructor(kind: ExecuteErrorKind, cause?: unknown) {
    super(kind === "send" ? "the terminal request could not be sent" : "the terminal request did not encode", cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
  }
}
