// Who is on the other end, and by what proof.
//
// Three frames of type `0`, in order: the connector's offer, the
// connectee's answer, and the connector's proof — see
// `../handshake/index.ts` for the rules of the exchange. Either end may
// be the connector, so every payload here is written and read alike.

import { utf8 } from "../encode.js";
import { text } from "../decode.js";

/** The length of a one-time X25519 public key, in bytes: the u-coordinate of a point of Curve25519, little-endian, RFC 7748 §5. */
export const EXCHANGE_LEN = 32;

/** The length of a one-time ML-KEM-1024 encapsulation key, in bytes: its encoding as FIPS 203 §7.1 lays it out. */
export const ENCAPSULATION_KEY_LEN = 1568;

/** The length of an ML-KEM-1024 ciphertext, in bytes: its encoding as FIPS 203 §7.2 lays it out. */
export const CIPHERTEXT_LEN = 1568;

/** The length of an identity's public key, in bytes: an ML-DSA-87 public key, encoded as FIPS 204 Algorithm 22 encodes one. */
export const PUBLIC_KEY_LEN = 2592;

/** The length of a signature, in bytes: an ML-DSA-87 signature, encoded as FIPS 204 Algorithm 26 encodes one. */
export const SIGNATURE_LEN = 4627;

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
 * a connection: its two one-time public keys, its identity's public
 * key, then its token.
 *
 * 1. **The one-time X25519 key.** The first `EXCHANGE_LEN` bytes: an
 *    X25519 public key made for this connection and no other.
 * 2. **The one-time encapsulation key.** The next
 *    `ENCAPSULATION_KEY_LEN` bytes: an ML-KEM-1024 encapsulation key
 *    made for this connection and no other.
 * 3. **The identity key.** The next `PUBLIC_KEY_LEN` bytes: the
 *    ML-DSA-87 public key the connector's token is bound to.
 * 4. **The token.** Every byte after them: an RFC 7519 JWT as UTF-8,
 *    and nothing else — no length, since WebSocket delimits the
 *    message.
 * 5. **Malformed.** A payload shorter than the three keys, a payload
 *    with no byte after them, and a token that is not UTF-8.
 */
export interface Offer {
  /** The connector's one-time X25519 public key. */
  readonly exchange: Uint8Array;
  /** The connector's one-time ML-KEM-1024 encapsulation key. */
  readonly encapsulation: Uint8Array;
  /** The public key the connector's token is bound to. */
  readonly key: Uint8Array;
  /** The connector's token. */
  readonly token: string;
}

/**
 * The payload of the connectee's one auth frame, in answer to an
 * `Offer` it accepts: its one-time public key, the ciphertext
 * encapsulated to the connector's encapsulation key, its identity's
 * public key, its signature, then its token.
 *
 * 1. **The one-time X25519 key.** The first `EXCHANGE_LEN` bytes: an
 *    X25519 public key made for this connection and no other.
 * 2. **The ciphertext.** The next `CIPHERTEXT_LEN` bytes: an
 *    ML-KEM-1024 ciphertext, encapsulated to the encapsulation key of
 *    the `Offer` it answers.
 * 3. **The identity key.** The next `PUBLIC_KEY_LEN` bytes: the
 *    ML-DSA-87 public key the connectee's token is bound to.
 * 4. **The signature.** The next `SIGNATURE_LEN` bytes: an ML-DSA-87
 *    signature by the identity key's private half, over the
 *    handshake's transcript as the connectee signs it.
 * 5. **The token.** Every byte after it: an RFC 7519 JWT as UTF-8.
 * 6. **Malformed.** A payload shorter than its fixed fields, a payload
 *    with no byte after them, and a token that is not UTF-8.
 */
export interface Answer {
  /** The connectee's one-time X25519 public key. */
  readonly exchange: Uint8Array;
  /** The ciphertext encapsulated to the connector's encapsulation key. */
  readonly ciphertext: Uint8Array;
  /** The public key the connectee's token is bound to. */
  readonly key: Uint8Array;
  /** The connectee's signature over the transcript. */
  readonly signature: Uint8Array;
  /** The connectee's token. */
  readonly token: string;
}

/**
 * The payload of the connector's second auth frame, the handshake's
 * last: its signature, and nothing else.
 *
 * 1. **The signature.** Exactly `SIGNATURE_LEN` bytes: an ML-DSA-87
 *    signature by the private half of the connector's identity key,
 *    over the handshake's transcript as the connector signs it.
 * 2. **Malformed.** A payload of any other length.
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

/** An offer's bytes: the three keys, then the token's own bytes. */
export function encodeOffer(offer: Offer): Uint8Array {
  return joined([offer.exchange, offer.encapsulation, offer.key, utf8(offer.token)]);
}

/** An offer read: short, no token, or not UTF-8 is the `AuthError`. */
export function decodeOffer(bytes: Uint8Array): Offer {
  const exchange = fixed(bytes, 0, EXCHANGE_LEN);
  const encapsulation = fixed(bytes, EXCHANGE_LEN, ENCAPSULATION_KEY_LEN);
  const key = fixed(bytes, EXCHANGE_LEN + ENCAPSULATION_KEY_LEN, PUBLIC_KEY_LEN);
  return { exchange, encapsulation, key, token: token(bytes.subarray(EXCHANGE_LEN + ENCAPSULATION_KEY_LEN + PUBLIC_KEY_LEN)) };
}

/** An answer's bytes: the one-time key, the ciphertext, the identity key, the signature, then the token's own bytes. */
export function encodeAnswer(answer: Answer): Uint8Array {
  return joined([answer.exchange, answer.ciphertext, answer.key, answer.signature, utf8(answer.token)]);
}

/** An answer read: short, no token, or not UTF-8 is the `AuthError`. */
export function decodeAnswer(bytes: Uint8Array): Answer {
  let at = 0;
  const next = (length: number) => {
    const field = fixed(bytes, at, length);
    at += length;
    return field;
  };
  const exchange = next(EXCHANGE_LEN);
  const ciphertext = next(CIPHERTEXT_LEN);
  const key = next(PUBLIC_KEY_LEN);
  const signature = next(SIGNATURE_LEN);
  return { exchange, ciphertext, key, signature, token: token(bytes.subarray(at)) };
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
