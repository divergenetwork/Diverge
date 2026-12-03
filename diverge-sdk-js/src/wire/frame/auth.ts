// Who is on the other end, and by what proof.
//
// Three frames of type `0`, in order: the connector's offer, the
// connectee's answer, and the connector's proof — see
// `../handshake/index.ts` for the rules of the exchange. Either end may
// be the connector, so every payload here is written and read alike.

import { utf8 } from "../encode.js";
import { text } from "../decode.js";

/** The length of a public key, in bytes: a point of the curve P-256 in the uncompressed form of SEC 1 §2.3.3 — the byte `4`, the 32 bytes of `x`, the 32 bytes of `y`. */
export const POINT_LEN = 65;

/** The length of a signature, in bytes: an ECDSA signature over P-256, the 32 bytes of `r` then the 32 bytes of `s`. */
export const SIGNATURE_LEN = 64;

/** The length of a key's thumbprint, in bytes: an RFC 7638 SHA-256 thumbprint. */
export const THUMBPRINT_LEN = 32;

/** Why an auth payload could not be read. */
export type AuthErrorKind = "short" | "no_token" | "utf8" | "long";

/**
 * A payload that could not be read: fewer bytes than the fixed fields
 * it begins with; no byte after them, where a token follows them; a
 * token that is not UTF-8; or a byte after the signature, where
 * nothing follows it. Its receiver closes the connection, and sends
 * nothing.
 */
export class AuthError extends Error {
  /** Which. */
  readonly kind: AuthErrorKind;

  constructor(kind: AuthErrorKind, cause?: unknown) {
    super(
      kind === "short"
        ? "the auth payload is shorter than its fixed fields"
        : kind === "no_token"
          ? "the auth payload holds no token"
          : kind === "utf8"
            ? "the auth payload's token is not utf-8"
            : "the auth payload holds bytes after its signature",
      cause === undefined ? undefined : { cause },
    );
    this.name = "AuthError";
    this.kind = kind;
  }
}

/**
 * The payload of the connector's first auth frame, the first frame of
 * a connection:
 *
 * 1. **The one-time key.** The first `POINT_LEN` bytes: a P-256 public
 *    key made for this connection and no other.
 * 2. **The identity key.** The next `POINT_LEN` bytes: the P-256
 *    public key the connector's token is bound to.
 * 3. **The token.** Every byte after them: an RFC 7519 JWT as UTF-8,
 *    and nothing else — no length, since WebSocket delimits the
 *    message.
 * 4. **Malformed.** A payload shorter than the two keys, a payload
 *    with no byte after them, and a token that is not UTF-8.
 */
export interface Offer {
  /** The connector's one-time public key. */
  readonly exchange: Uint8Array;
  /** The public key the connector's token is bound to. */
  readonly key: Uint8Array;
  /** The connector's token. */
  readonly token: string;
}

/**
 * The payload of the connectee's one auth frame, in answer to an
 * `Offer` it accepts:
 *
 * 1. **The one-time key.** The first `POINT_LEN` bytes.
 * 2. **The identity key.** The next `POINT_LEN` bytes: the key the
 *    connectee's token is bound to.
 * 3. **The signature.** The next `SIGNATURE_LEN` bytes: an ECDSA
 *    signature by the identity key's private half, over the
 *    handshake's transcript as the connectee signs it.
 * 4. **The token.** Every byte after it: an RFC 7519 JWT as UTF-8.
 * 5. **Malformed.** A payload shorter than the two keys and the
 *    signature, a payload with no byte after them, and a token that
 *    is not UTF-8.
 */
export interface Answer {
  /** The connectee's one-time public key. */
  readonly exchange: Uint8Array;
  /** The public key the connectee's token is bound to. */
  readonly key: Uint8Array;
  /** The connectee's signature over the transcript. */
  readonly signature: Uint8Array;
  /** The connectee's token. */
  readonly token: string;
}

/**
 * The payload of the connector's second auth frame, the handshake's
 * last: exactly `SIGNATURE_LEN` bytes, an ECDSA signature by the
 * private half of the connector's identity key over the transcript as
 * the connector signs it. A payload of any other length is malformed.
 */
export interface Proof {
  /** The connector's signature over the transcript. */
  readonly signature: Uint8Array;
}

/** `parts`, one after another. */
function joined(parts: readonly Uint8Array[]): Uint8Array {
  const out = new Uint8Array(parts.reduce((length, part) => length + part.length, 0));
  let at = 0;
  for (const part of parts) {
    out.set(part, at);
    at += part.length;
  }
  return out;
}

/** The token `bytes` are: every one of them, as UTF-8, and at least one. */
function token(bytes: Uint8Array): string {
  if (bytes.length === 0) {
    throw new AuthError("no_token");
  }
  try {
    return text(bytes);
  } catch (cause) {
    throw new AuthError("utf8", cause);
  }
}

/** `length` bytes of a fixed field; fewer is `short`. */
function fixed(bytes: Uint8Array, at: number, length: number): Uint8Array {
  if (bytes.length < at + length) {
    throw new AuthError("short");
  }
  return bytes.subarray(at, at + length);
}

/** An offer's bytes: the two keys, then the token's own bytes. */
export function encodeOffer(offer: Offer): Uint8Array {
  return joined([offer.exchange, offer.key, utf8(offer.token)]);
}

/** An offer read: short, no token, or not UTF-8 is the `AuthError`. */
export function decodeOffer(bytes: Uint8Array): Offer {
  return { exchange: fixed(bytes, 0, POINT_LEN), key: fixed(bytes, POINT_LEN, POINT_LEN), token: token(bytes.subarray(2 * POINT_LEN)) };
}

/** An answer's bytes: the two keys, the signature, then the token's own bytes. */
export function encodeAnswer(answer: Answer): Uint8Array {
  return joined([answer.exchange, answer.key, answer.signature, utf8(answer.token)]);
}

/** An answer read: short, no token, or not UTF-8 is the `AuthError`. */
export function decodeAnswer(bytes: Uint8Array): Answer {
  const at = 2 * POINT_LEN + SIGNATURE_LEN;
  return {
    exchange: fixed(bytes, 0, POINT_LEN),
    key: fixed(bytes, POINT_LEN, POINT_LEN),
    signature: fixed(bytes, 2 * POINT_LEN, SIGNATURE_LEN),
    token: token(bytes.subarray(at)),
  };
}

/** A proof's bytes: the signature's own. */
export function encodeProof(proof: Proof): Uint8Array {
  return proof.signature;
}

/** A proof read: short, or long, is the `AuthError`. */
export function decodeProof(bytes: Uint8Array): Proof {
  const signature = fixed(bytes, 0, SIGNATURE_LEN);
  if (bytes.length > SIGNATURE_LEN) {
    throw new AuthError("long");
  }
  return { signature };
}
