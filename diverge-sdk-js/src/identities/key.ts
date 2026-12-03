// An identity's key: the private half of what its tokens are bound to.

import { createECDH } from "node:crypto";
import { open, readFile, rename } from "node:fs/promises";
import { POINT_LEN } from "../wire/frame/auth.js";
import { thumbprint } from "../wire/client/transcript.js";
import { owned } from "../wire/seal.js";
import { decodeBase64url, encodeBase64url } from "./base64url.js";
import { IdentityError } from "./error.js";
import type { Paths } from "./name.js";

/** The key type every key here is. */
const KTY = "EC";

/** The curve every key here is on. */
const CRV = "P-256";

/** The key type of a key of the former kind — rule 4. */
const FORMER = "OKP";

/** The length of a P-256 private scalar, in bytes. */
const SCALAR_LEN = 32;

/**
 * An identity's key on this host: a P-256 key pair, whose public half
 * every access token of the identity is bound to — by its thumbprint,
 * in the token's `cnf.jkt` — and whose private half signs each proof
 * sent to the issuer and each handshake the identity is presented in.
 * The same key the Rust SDK reads and writes, in the same file. The
 * rules:
 *
 * 1. **One per identity, per host**, kept beside the identity's file as
 *    `<subject>.key`, and never leaving the host.
 * 2. **Made by itself, when first needed**: by a login, or by the first
 *    token asked for of an identity signed in before it had one.
 * 3. **Never replaced.** A key that exists is the identity's for as
 *    long as the identity is on the host.
 * 4. **A key of another kind is none.** A key file holding an Ed25519
 *    key — `kty` `OKP` — is read as no key, and replaced by a new one.
 * 5. **Sent only as its public half.** The private half is read by
 *    this module alone, to sign, and is held as a WebCrypto key that
 *    cannot be exported.
 * 6. **Kept as the file is.** Written whole to a staging file, made
 *    owner-only, and renamed over the key, under the identity's lock.
 *    The file is a JSON Web Key, RFC 7518 §6.2, private part included:
 *    `{"kty":"EC","crv":"P-256","x":…,"y":…,"d":…}`, pretty-printed
 *    as the Rust writes it.
 * 7. **Gone with the identity.**
 *
 * It serializes, prints and inspects as `Key(<hidden>)`. Its `sign` is
 * what a handshake's `Presented.sign` is.
 */
export class Key {
  /** The private half, for signing only. */
  readonly #signing: CryptoKey;
  /** The public half: the uncompressed point. */
  readonly #public: Uint8Array;

  private constructor(signing: CryptoKey, point: Uint8Array) {
    this.#signing = signing;
    this.#public = point;
  }

  /**
   * The key whose private scalar is `scalar`, its public half derived
   * from it; `null` where it is no scalar of the curve.
   */
  static async fromScalar(scalar: Uint8Array): Promise<Key | null> {
    if (scalar.length > SCALAR_LEN || scalar.length < 24) {
      return null;
    }
    const padded = new Uint8Array(SCALAR_LEN);
    padded.set(scalar, SCALAR_LEN - scalar.length);
    if (padded.every((byte) => byte === 0)) {
      return null;
    }
    let point: Uint8Array;
    try {
      const ecdh = createECDH("prime256v1");
      ecdh.setPrivateKey(padded);
      point = new Uint8Array(ecdh.getPublicKey(null, "uncompressed"));
    } catch {
      return null;
    }
    const signing = await crypto.subtle.importKey(
      "jwk",
      { kty: KTY, crv: CRV, x: encodeBase64url(point.subarray(1, 33)), y: encodeBase64url(point.subarray(33, 65)), d: encodeBase64url(padded) },
      { name: "ECDSA", namedCurve: CRV },
      false,
      ["sign"],
    );
    return new Key(signing, point);
  }

  /** A new key, from the system's randomness. A draw that is no scalar of the curve is drawn again. */
  static async generate(): Promise<{ key: Key; scalar: Uint8Array }> {
    for (;;) {
      const scalar = crypto.getRandomValues(new Uint8Array(SCALAR_LEN));
      const key = await Key.fromScalar(scalar);
      if (key !== null) {
        return { key, scalar };
      }
    }
  }

  /** The public half: the uncompressed point, sixty-five bytes. */
  public(): Uint8Array {
    return this.#public.slice();
  }

  /** The two coordinates of the public half, each as unpadded base64url. */
  coordinates(): { x: string; y: string } {
    return { x: encodeBase64url(this.#public.subarray(1, 33)), y: encodeBase64url(this.#public.subarray(33, POINT_LEN)) };
  }

  /** The public half as the JSON Web Key a proof carries: `{"kty":"EC","crv":"P-256","x":"…","y":"…"}`, those four members and no other. */
  jwk(): string {
    const { x, y } = this.coordinates();
    return `{"kty":"${KTY}","crv":"${CRV}","x":"${x}","y":"${y}"}`;
  }

  /** The public half's RFC 7638 thumbprint: what a token bound to this key carries as `cnf.jkt`. */
  thumbprint(): Promise<Uint8Array> {
    return thumbprint(this.#public);
  }

  /** The ECDSA signature of `message` over P-256 with SHA-256: the 32 bytes of `r` then the 32 bytes of `s`. */
  async sign(message: Uint8Array): Promise<Uint8Array> {
    return new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, this.#signing, owned(message)));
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
 * The key at `paths`, or `null` when there is no such file, or the file
 * holds a key of the former kind — rule 4. Any other file that is not a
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
  const notOne = (why: string) => new IdentityError({ kind: "key", path: paths.key, why });
  let stored: unknown;
  try {
    stored = JSON.parse(text);
  } catch (error) {
    throw notOne(error instanceof Error ? error.message : String(error));
  }
  if (typeof stored !== "object" || stored === null) {
    throw notOne("it is not a JSON object");
  }
  const { kty, crv, x, y, d } = stored as Record<string, unknown>;
  if (typeof kty !== "string" || typeof crv !== "string" || typeof x !== "string" || typeof d !== "string" || (y !== undefined && typeof y !== "string")) {
    throw notOne("it lacks `kty`, `crv`, `x` or `d` as text");
  }
  if (kty === FORMER) {
    return null;
  }
  if (kty !== KTY || crv !== CRV) {
    throw notOne("it is not a P-256 key");
  }
  const scalar = decodeBase64url(d, false);
  if (scalar === null) {
    throw notOne("its private part is not base64url");
  }
  const key = await Key.fromScalar(scalar);
  scalar.fill(0);
  if (key === null) {
    throw notOne("its private part is no key of the curve");
  }
  // The public part is the private part's own: a file whose two halves
  // disagree was not written here.
  const coordinates = key.coordinates();
  if (coordinates.x !== x || coordinates.y !== (y ?? "")) {
    throw notOne("its public part is not its private part's");
  }
  return key;
}

/** Write the key whose scalar is `scalar` at `paths`, as rule 6 says. The caller holds the lock, and the folder exists. */
async function writeKey(paths: Paths, key: Key, scalar: Uint8Array): Promise<void> {
  const { x, y } = key.coordinates();
  const text = JSON.stringify({ kty: KTY, crv: CRV, x, y, d: encodeBase64url(scalar) }, null, 2);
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

/** The key at `paths`, made and written where there is none — rules 2 and 4. The caller holds the lock, and the folder exists. */
export async function ensureKey(paths: Paths): Promise<Key> {
  const read = await readKey(paths);
  if (read !== null) {
    return read;
  }
  const { key, scalar } = await Key.generate();
  try {
    await writeKey(paths, key, scalar);
  } finally {
    scalar.fill(0);
  }
  return key;
}
