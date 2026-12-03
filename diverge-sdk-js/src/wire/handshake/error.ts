// Why a handshake did not complete.

/**
 * Which step: the connection gone before the other end's handshake
 * frame; its frame not an auth frame; its frame unreadable; the other
 * end's key not the one its token is bound to; its signature not its
 * key's over this handshake; a key exchange that yielded no shared
 * secret; this end with no token to present; the other end's token not
 * accepted; or a frame that could not be sent.
 */
export type HandshakeErrorKind = "ended" | "not_auth" | "malformed" | "key" | "signature" | "exchange" | "present" | "refused" | "send";

/**
 * What `connect` and `accept` fail with — `handshake.Error`, by the
 * Rust's name. None of it reaches the other end, which sees only the
 * close: these are for the caller, which closes the connection, and
 * its log.
 */
export class HandshakeError extends Error {
  /** Which step. */
  readonly kind: HandshakeErrorKind;

  constructor(kind: HandshakeErrorKind, cause?: unknown) {
    super(`the handshake did not complete: ${kind.replace("_", " ")}`, cause === undefined ? undefined : { cause });
    this.name = "HandshakeError";
    this.kind = kind;
  }
}
