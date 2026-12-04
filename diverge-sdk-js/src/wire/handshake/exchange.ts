// The one-time key exchange: X25519 and ML-KEM-1024, together.

import { x25519 } from "@noble/curves/ed25519.js";
import { ml_kem1024 } from "@noble/post-quantum/ml-kem.js";
import { CIPHERTEXT_LEN, ENCAPSULATION_KEY_LEN, EXCHANGE_LEN } from "../frame/auth.js";

/** The length of the input key the session keys are drawn from, in bytes: the ML-KEM-1024 shared secret, then the X25519 one. */
export const SHARED_LEN = 64;

/**
 * The X25519 shared secret of `secret` with `theirs`, RFC 7748 §6.1,
 * or `undefined` where it is all zero: the other end's one-time key is
 * a point of small order, and the exchange yields nothing. The library
 * refuses such a point before the ladder runs, which is the same set
 * of keys the all-zero check refuses after it.
 */
function diffieHellman(secret: Uint8Array, theirs: Uint8Array): Uint8Array | undefined {
  let shared: Uint8Array;
  try {
    shared = x25519.getSharedSecret(secret, theirs);
  } catch {
    return undefined;
  }
  return shared.every((byte) => byte === 0) ? undefined : shared;
}

/** The input key, `kem ‖ x25519`, sixty-four bytes. */
function joined(kem: Uint8Array, shared: Uint8Array): Uint8Array {
  const out = new Uint8Array(SHARED_LEN);
  out.set(kem, 0);
  out.set(shared, 32);
  return out;
}

/**
 * The connector's one-time keys: an X25519 secret and an ML-KEM-1024
 * decapsulation key, made for one handshake, their public halves sent
 * in its `Offer`, and their private halves spent on the one agreement
 * and let go.
 */
export class Offered {
  readonly #x25519: Uint8Array;
  readonly #decapsulation: Uint8Array;
  /** The public X25519 key, as it is sent. */
  readonly exchange: Uint8Array;
  /** The encapsulation key, as it is sent. */
  readonly encapsulation: Uint8Array;

  private constructor(secret: Uint8Array, decapsulation: Uint8Array, exchange: Uint8Array, encapsulation: Uint8Array) {
    this.#x25519 = secret;
    this.#decapsulation = decapsulation;
    this.exchange = exchange;
    this.encapsulation = encapsulation;
  }

  /**
   * New keys, from the platform's randomness: 32 bytes for the X25519
   * secret, and the 64 bytes `d ‖ z` of FIPS 203 Algorithm 19 for the
   * ML-KEM-1024 key pair.
   */
  static new(): Offered {
    const x25519Seed = crypto.getRandomValues(new Uint8Array(32));
    const kemSeed = crypto.getRandomValues(new Uint8Array(64));
    try {
      return Offered.fromSeeds(x25519Seed, kemSeed);
    } finally {
      kemSeed.fill(0);
    }
  }

  /** The keys these seeds make: the X25519 secret, and the ML-KEM-1024 seed `d ‖ z`. */
  static fromSeeds(x25519Secret: Uint8Array, kemSeed: Uint8Array): Offered {
    const { publicKey, secretKey } = ml_kem1024.keygen(kemSeed);
    return new Offered(x25519Secret, secretKey, x25519.getPublicKey(x25519Secret), publicKey);
  }

  /**
   * What these keys and the connectee's answer agree on: its X25519
   * key `theirs` and the `ciphertext` it encapsulated to this end's
   * encapsulation key — `undefined` where the X25519 shared secret is
   * all zero. A ciphertext that is not the encapsulation of anything
   * decapsulates, as FIPS 203 has it, to a secret the connectee does
   * not hold, and the first sealed frame does not open. The private
   * halves are zeroed once spent.
   */
  agree(theirs: Uint8Array, ciphertext: Uint8Array): Uint8Array | undefined {
    try {
      if (theirs.length !== EXCHANGE_LEN || ciphertext.length !== CIPHERTEXT_LEN) {
        return undefined;
      }
      const shared = diffieHellman(this.#x25519, theirs);
      if (shared === undefined) {
        return undefined;
      }
      const kem = ml_kem1024.decapsulate(ciphertext, this.#decapsulation);
      const input = joined(kem, shared);
      kem.fill(0);
      shared.fill(0);
      return input;
    } finally {
      this.#x25519.fill(0);
      this.#decapsulation.fill(0);
    }
  }
}

/**
 * What the connectee answers an offer with: its own one-time X25519
 * public key and the ML-KEM-1024 ciphertext, both sent in its
 * `Answer`, and what the two agree on.
 */
export interface Answered {
  /** The connectee's one-time X25519 public key. */
  readonly exchange: Uint8Array;
  /** The ciphertext, encapsulated to the connector's encapsulation key. */
  readonly ciphertext: Uint8Array;
  /** What the exchange agrees on: the input key, sixty-four bytes. */
  readonly shared: Uint8Array;
}

/**
 * The answer to the connector's X25519 key `theirs` and its
 * `encapsulation` key, from the platform's randomness: a one-time
 * X25519 secret, spent at once, and the 32 bytes `m` of FIPS 203
 * Algorithm 17. `undefined` where the encapsulation key is not one —
 * its coefficients not reduced, FIPS 203 §7.2 — or the X25519 shared
 * secret is all zero.
 */
export function answer(theirs: Uint8Array, encapsulation: Uint8Array): Answered | undefined {
  const x25519Secret = crypto.getRandomValues(new Uint8Array(32));
  const m = crypto.getRandomValues(new Uint8Array(32));
  try {
    return answerFromSeeds(theirs, encapsulation, x25519Secret, m);
  } finally {
    x25519Secret.fill(0);
    m.fill(0);
  }
}

/** The answer these seeds make: the X25519 secret, and the encapsulation's randomness `m`. */
export function answerFromSeeds(theirs: Uint8Array, encapsulation: Uint8Array, x25519Secret: Uint8Array, m: Uint8Array): Answered | undefined {
  if (theirs.length !== EXCHANGE_LEN || encapsulation.length !== ENCAPSULATION_KEY_LEN) {
    return undefined;
  }
  let encapsulated: { cipherText: Uint8Array; sharedSecret: Uint8Array };
  try {
    encapsulated = ml_kem1024.encapsulate(encapsulation, m);
  } catch {
    return undefined;
  }
  const exchange = x25519.getPublicKey(x25519Secret);
  const shared = diffieHellman(x25519Secret, theirs);
  if (shared === undefined) {
    encapsulated.sharedSecret.fill(0);
    return undefined;
  }
  const input = joined(encapsulated.sharedSecret, shared);
  encapsulated.sharedSecret.fill(0);
  shared.fill(0);
  return { exchange, ciphertext: encapsulated.cipherText, shared: input };
}
