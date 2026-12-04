// An identity's key: the private half of what its tokens are bound to.

import { ml_dsa87 } from "@noble/post-quantum/ml-dsa.js";
import { open, readFile, rename } from "node:fs/promises";
import { thumbprint } from "../wire/handshake/thumbprint.js";
import { decodeBase64url, encodeBase64url } from "./base64url.js";
import { IdentityError } from "./error.js";
import type { Paths } from "./name.js";

/** The key type every key here is, RFC 9964. */
const KTY = "AKP";

/** The algorithm every key here is for, RFC 9964. */
const ALG = "ML-DSA-87";

/** The key types of the keys of former kinds — rule 4: P-256, and Ed25519. */
const FORMER = ["EC", "OKP"];

/** The length of the seed a key is made from, in bytes: FIPS 204's `ξ`. */
const SEED_LEN = 32;

/** Each key's seed, what its file keeps: held apart from the class, so that nothing outside this module reads it. */
const SEEDS = new WeakMap<Key, Uint8Array>();

/**
 * An identity's key on this host: an ML-DSA-87 key pair, FIPS 204,
 * whose public half every access token of the identity is bound to —
 * by its thumbprint, in the token's `cnf.jkt` — and whose private half
 * signs each proof sent to the issuer and each handshake the identity
 * is presented in. The same key the Rust SDK reads and writes, in the
 * same file. The rules:
 *
 * 1. **One per identity, per host.** The key is kept beside the
 *    identity's file, as `<subject>.key`, and never leaves the host.
 *    The same identity signed in on another host has another key
 *    there.
 * 2. **Made by itself, when first needed.** A login makes the key
 *    where the identity has none, and so does the first token asked
 *    for of an identity that was signed in before it had one. Nothing
 *    else makes a key, and nobody is asked to.
 * 3. **Never replaced.** A key that exists is the identity's for as
 *    long as the identity is on the host: the issuer binds the
 *    identity's refresh token to it at the login, and no other key
 *    spends that refresh token. An identity whose key file was taken
 *    away signs in again.
 * 4. **A key of another kind is none.** A key file that holds a P-256
 *    key or an Ed25519 key — `kty` `EC` or `OKP`, what a key was
 *    before keys were ML-DSA-87 — is read as no key, and replaced by a
 *    new one. The refresh token the issuer bound to the former key is
 *    spent by no other, so the identity signs in again — see the
 *    `rekeyed` error.
 * 5. **Sent only as its public half.** The public half goes to the
 *    issuer inside each proof, and to a peer in each handshake. The
 *    private half is read by this module alone, to sign.
 * 6. **Kept as the file is.** Written whole to a staging file, made
 *    owner-only, and renamed over the key, under the identity's lock.
 *    The file is the key as a private JSON Web Key of RFC 9964,
 *    pretty-printed: `kty` `AKP`, `alg` `ML-DSA-87`, `pub` the public
 *    key's 2592 bytes and `priv` the 32-byte seed of FIPS 204
 *    Algorithm 1 the key is made from, each as unpadded base64url. A
 *    file whose `pub` is not its `priv`'s is not a key this module
 *    wrote.
 * 7. **Gone with the identity.** Removing an identity removes its key.
 * 8. **Hedged signatures.** Each signature is FIPS 204 Algorithm 2,
 *    `ML-DSA.Sign`, pure, with the empty context, hedged with 32 fresh
 *    bytes of the platform's randomness.
 *
 * It serializes, prints and inspects as `Key(<hidden>)`. Its `sign` is
 * what a handshake's `Presented.sign` is.
 */
export class Key {
  /** The private key, expanded from the seed. */
  readonly #signing: Uint8Array;
  /** The public key, encoded. */
  readonly #public: Uint8Array;

  private constructor(seed: Uint8Array, signing: Uint8Array, public_: Uint8Array) {
    SEEDS.set(this, seed);
    this.#signing = signing;
    this.#public = public_;
  }

  /** The key the 32-byte `seed` makes: FIPS 204 Algorithm 6, `ML-DSA.KeyGen_internal`. The key keeps a copy of the seed. */
  static fromSeed(seed: Uint8Array): Key {
    const kept = seed.slice();
    const { secretKey, publicKey } = ml_dsa87.keygen(kept);
    return new Key(kept, secretKey, publicKey);
  }

  /** A new key, from 32 bytes of the platform's randomness. */
  static generate(): Key {
    const seed = crypto.getRandomValues(new Uint8Array(SEED_LEN));
    try {
      return Key.fromSeed(seed);
    } finally {
      seed.fill(0);
    }
  }

  /** The public half: the encoded ML-DSA-87 public key, 2592 bytes. */
  public(): Uint8Array {
    return this.#public.slice();
  }

  /** The public half as the JSON Web Key a proof carries, RFC 9964: `{"kty":"AKP","alg":"ML-DSA-87","pub":"…"}`, those three members and no other. */
  jwk(): string {
    return `{"kty":"${KTY}","alg":"${ALG}","pub":"${encodeBase64url(this.#public)}"}`;
  }

  /** The public half's RFC 7638 thumbprint: what a token bound to this key carries as `cnf.jkt`. */
  thumbprint(): Promise<Uint8Array> {
    return thumbprint(this.#public);
  }

  /** The ML-DSA-87 signature of `message`, pure, with the empty context, hedged — rule 8: its 4627 bytes. */
  async sign(message: Uint8Array): Promise<Uint8Array> {
    return ml_dsa87.sign(message, this.#signing);
  }

  /** Never the key. */
  toString(): string {
    return "Key(<hidden>)";
  }

  /** Never the key. */
  toJSON(): string {
    return "Key(<hidden>)";
  }

  /** Never the key. */
  [Symbol.for("nodejs.util.inspect.custom")](): string {
    return "Key(<hidden>)";
  }
}

/**
 * The key the file's text `text` holds, or `null` where it holds a key
 * of a former kind — rule 4. Anything else that is not a key this
 * module, or the Rust's, wrote is the reason it is not, thrown by
 * `notOne`.
 */
function parseKey(text: string, notOne: (why: string) => Error): Key | null {
  let stored: unknown;
  try {
    stored = JSON.parse(text);
  } catch (error) {
    throw notOne(error instanceof Error ? error.message : String(error));
  }
  if (typeof stored !== "object" || stored === null || Array.isArray(stored)) {
    throw notOne("it is not a JSON object");
  }
  const { kty, alg = "", pub = "", priv = "" } = stored as { [member: string]: unknown };
  if (typeof kty !== "string" || typeof alg !== "string" || typeof pub !== "string" || typeof priv !== "string") {
    throw notOne("its `kty`, `alg`, `pub` or `priv` is not text");
  }
  if (FORMER.includes(kty)) {
    return null;
  }
  if (kty !== KTY || alg !== ALG) {
    throw notOne("it is not an ML-DSA-87 key");
  }
  const seed = decodeBase64url(priv, false);
  if (seed === null) {
    throw notOne("its private part is not base64url");
  }
  if (seed.length !== SEED_LEN) {
    seed.fill(0);
    throw notOne("its private part is not a 32-byte seed");
  }
  const key = Key.fromSeed(seed);
  seed.fill(0);
  // The public part is the private part's own: a file whose two halves
  // disagree was not written here.
  if (encodeBase64url(key.public()) !== pub) {
    throw notOne("its public part is not its private part's");
  }
  return key;
}

/**
 * The key at `paths`, or `null` when there is no such file, or the file
 * holds a key of a former kind — rule 4. Any other file that is not a
 * key this module, or the Rust's, wrote is `key`. The caller holds the
 * lock.
 */
export async function readKey(paths: Paths): Promise<Key | null> {
  let text: string;
  try {
    text = await readFile(paths.key, "utf8");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return null;
    }
    throw new IdentityError({ kind: "io", path: paths.key }, error);
  }
  return parseKey(text, (why) => new IdentityError({ kind: "key", path: paths.key, why }));
}

/** Write `key` at `paths`, as rule 6 says. The caller holds the lock, and the folder exists. */
async function writeKey(paths: Paths, key: Key): Promise<void> {
  const seed = SEEDS.get(key) as Uint8Array;
  const text = JSON.stringify({ kty: KTY, alg: ALG, pub: encodeBase64url(key.public()), priv: encodeBase64url(seed) }, null, 2);
  await writeWhole(paths.key_staging, paths.key, text);
}

/**
 * `text` written to `staging` — created owner-only, written whole,
 * synced — and renamed over `target`, so a reader finds the old file
 * or the new one and never a part of either.
 */
export async function writeWhole(staging: string, target: string, text: string): Promise<void> {
  try {
    const file = await open(staging, "w", 0o600);
    try {
      await file.writeFile(text);
      await file.sync();
    } finally {
      await file.close();
    }
  } catch (error) {
    throw new IdentityError({ kind: "io", path: staging }, error);
  }
  try {
    await rename(staging, target);
  } catch (error) {
    throw new IdentityError({ kind: "io", path: target }, error);
  }
}

/**
 * The key at `paths`, made and written where there is none — rules 2
 * and 4 — and whether it was made now. The caller holds the lock, and
 * the folder exists.
 */
export async function ensureKey(paths: Paths): Promise<{ key: Key; made: boolean }> {
  const read = await readKey(paths);
  if (read !== null) {
    return { key: read, made: false };
  }
  const key = Key.generate();
  await writeKey(paths, key);
  return { key, made: true };
}
