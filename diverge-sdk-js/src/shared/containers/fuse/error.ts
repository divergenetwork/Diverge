// Why a FUSE frame could not be read or written.

/** Which rule a FUSE frame broke. */
export type FuseErrorKind = "empty" | "unknown_kind" | "truncated" | "utf8" | "length" | RequestErrorKind | RequestEncodeErrorKind | ResponseErrorKind | ResponseEncodeErrorKind;

/**
 * A FUSE frame that is not one: no bytes at all; a leading byte that
 * names no variant; fewer bytes than the frame promises; a path, a
 * name or a message that is not UTF-8; or — writing one — a path or a
 * name longer than the 65535 bytes its two-byte length can state.
 */
export class FuseError extends Error {
  /** Which. */
  readonly kind: FuseErrorKind;

  constructor(kind: FuseErrorKind, detail?: number) {
    super(detail === undefined ? `the fuse frame is not one: ${kind}` : `the fuse frame is not one: ${kind} (${detail})`);
    this.name = "FuseError";
    this.kind = kind;
  }
}

/** Why a fuse ask could not be read. */
export type RequestErrorKind = "truncated" | "id_utf8" | "path_utf8";

/**
 * A fuse ask that could not be read: fewer bytes than the ask's fixed
 * part promises — a length prefix, or the id or path a prefix said was
 * there — an id that is not UTF-8, or a path that is not UTF-8.
 */
export class RequestError extends FuseError {
  declare readonly kind: RequestErrorKind;

  constructor(kind: RequestErrorKind) {
    super(kind);
    this.name = "RequestError";
  }
}

/** Why a fuse ask could not be written. */
export type RequestEncodeErrorKind = "id_length" | "path_length";

/**
 * A fuse ask that could not be written: an id, or a path that something
 * follows, of more bytes than a two-byte length prefix can say, with
 * how many there were.
 */
export class RequestEncodeError extends FuseError {
  declare readonly kind: RequestEncodeErrorKind;

  constructor(kind: RequestEncodeErrorKind, length: number) {
    super(kind, length);
    this.name = "RequestEncodeError";
  }
}

/** Why a fuse answer could not be read. */
export type ResponseErrorKind = "empty" | "unknown_kind" | "message_utf8" | "truncated" | "name_utf8";

/**
 * A fuse answer that could not be read: no bytes at all; a kind the
 * answer does not define, of the message or of an entry in a listing;
 * an error message that is not UTF-8; a listing shorter than its
 * counts and lengths promise, or a stat shorter than its bytes; or an
 * entry's name that is not UTF-8.
 */
export class ResponseError extends FuseError {
  declare readonly kind: ResponseErrorKind;

  constructor(kind: ResponseErrorKind, detail?: number) {
    super(kind, detail);
    this.name = "ResponseError";
  }
}

/** Why a fuse answer could not be written. */
export type ResponseEncodeErrorKind = "name_length";

/** A fuse answer that could not be written: an entry's name of more bytes than a two-byte length prefix can say, with how many. */
export class ResponseEncodeError extends FuseError {
  declare readonly kind: ResponseEncodeErrorKind;

  constructor(kind: ResponseEncodeErrorKind, length: number) {
    super(kind, length);
    this.name = "ResponseEncodeError";
  }
}
