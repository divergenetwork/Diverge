// An issuer's key set, as it is read.

import { PUBLIC_KEY_LEN } from "../../wire/frame/auth.js";
import { decodeBase64url } from "../base64url.js";

/** One key of a set, as far as it is read. */
export interface Jwk {
  /** `kid`: the key's id, which a token's header names. */
  readonly kid: string | null;
  /** `kty`: the key type, `AKP` for an ML-DSA-87 key, RFC 9964; empty where the key names none. */
  readonly kty: string;
  /** `alg`: the algorithm the key is for, `ML-DSA-87`. */
  readonly alg: string | null;
  /** `pub`: the public key, as unpadded base64url. */
  readonly pub: string | null;
}

/**
 * An issuer's JSON Web Key Set, RFC 7517 §5: its keys, each read as far
 * as a check needs it. A key of any kind is read, so that a set that
 * also publishes keys of other kinds is a set; only an ML-DSA-87 key
 * checks a token here.
 */
export interface KeySet {
  /** The keys. */
  readonly keys: readonly Jwk[];
}

/** A member that is absent or `null`, or else text; `undefined` where it is neither, which makes the set no set. */
function text(value: unknown): string | null | undefined {
  if (value === undefined || value === null) {
    return null;
  }
  return typeof value === "string" ? value : undefined;
}

/**
 * The key set `body` is, read as the Rust reads one: `keys` absent is
 * none; every key an object whose `kid`, `kty`, `alg` and `pub`, where
 * present, are text; any other member left unread. `null` where it is
 * no key set.
 */
export function keySet(body: unknown): KeySet | null {
  if (typeof body !== "object" || body === null || Array.isArray(body)) {
    return null;
  }
  const listed = (body as { keys?: unknown }).keys;
  if (listed === undefined || listed === null) {
    return { keys: [] };
  }
  if (!Array.isArray(listed)) {
    return null;
  }
  const keys: Jwk[] = [];
  for (const one of listed) {
    if (typeof one !== "object" || one === null || Array.isArray(one)) {
      return null;
    }
    const member = one as { [member: string]: unknown };
    const [kid, kty, alg, pub] = [text(member["kid"]), text(member["kty"]), text(member["alg"]), text(member["pub"])];
    if (kid === undefined || kty === undefined || alg === undefined || pub === undefined) {
      return null;
    }
    keys.push({ kid, kty: kty ?? "", alg, pub });
  }
  return { keys };
}

/** The key of `set` whose `kid` is `kid`, where the set holds one. */
export function find(set: KeySet, kid: string): Jwk | undefined {
  return set.keys.find((key) => key.kid === kid);
}

/**
 * The ML-DSA-87 public key `jwk` is, RFC 9964: `kty` `AKP`, `alg`
 * `ML-DSA-87`, and a `pub` of 2592 bytes as unpadded base64url.
 * `null` for any other key.
 */
export function mlDsa87(jwk: Jwk): Uint8Array | null {
  if (jwk.kty !== "AKP" || jwk.alg !== "ML-DSA-87" || jwk.pub === null) {
    return null;
  }
  const bytes = decodeBase64url(jwk.pub, false);
  return bytes !== null && bytes.length === PUBLIC_KEY_LEN ? bytes : null;
}
