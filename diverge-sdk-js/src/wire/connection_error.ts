// Why a connection failed.

/** Why a socket could not be opened or written. */
export type ConnectionErrorKind = "open" | "closed" | "send";

/**
 * The transport failing: a socket that would not open, a connection
 * already over, or a message the transport refused to carry. Only the
 * transport: nothing a peer can put in a message reaches here — a
 * payload this end cannot read is a payload, and what it means is
 * decided further up. `wire.connection.Error`, by the Rust's name.
 */
export class ConnectionError extends Error {
  /** Which. */
  readonly kind: ConnectionErrorKind;

  constructor(kind: ConnectionErrorKind, cause?: unknown) {
    super(
      kind === "open" ? "the socket could not be opened" : kind === "closed" ? "the socket is closed" : "the socket refused the message",
      cause === undefined ? undefined : { cause },
    );
    this.name = "ConnectionError";
    this.kind = kind;
  }
}
