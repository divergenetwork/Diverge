// An end's one-time key pair.

import { owned } from "../seal.js";

/** The curve of every one-time key. */
const CURVE = { name: "ECDH", namedCurve: "P-256" } as const;

/**
 * One end's one-time P-256 key pair: made for one handshake, its
 * public half sent, and its private half spent on the one agreement
 * and let go. Made by the platform's Web Crypto, never extractable.
 */
export class Exchange {
  readonly #pair: CryptoKeyPair;
  /** The public half, as it is sent: the uncompressed point. */
  readonly public: Uint8Array;

  private constructor(pair: CryptoKeyPair, public_: Uint8Array) {
    this.#pair = pair;
    this.public = public_;
  }

  /** A new pair, from the platform's randomness. */
  static async new(): Promise<Exchange> {
    const pair = (await crypto.subtle.generateKey(CURVE, false, ["deriveBits"])) as CryptoKeyPair;
    return new Exchange(pair, new Uint8Array(await crypto.subtle.exportKey("raw", pair.publicKey)));
  }

  /**
   * The secret this pair and `theirs`, the other end's public half,
   * share: the 32 bytes of the `x` coordinate of the elliptic-curve
   * Diffie-Hellman point, SEC 1 §3.3.1 — or `undefined` where `theirs`
   * is not an uncompressed point of the curve, which ends the
   * handshake.
   */
  async agree(theirs: Uint8Array): Promise<Uint8Array | undefined> {
    if (theirs[0] !== 4) {
      return undefined;
    }
    try {
      const key = await crypto.subtle.importKey("raw", owned(theirs), CURVE, false, []);
      return new Uint8Array(await crypto.subtle.deriveBits({ name: "ECDH", public: key }, this.#pair.privateKey, 256));
    } catch {
      return undefined;
    }
  }
}
