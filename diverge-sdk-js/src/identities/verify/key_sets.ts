// The cache, and verifying a token by it.

import { claims, segment, thumbprintOf } from "../claims.js";
import { decodeBase64url } from "../base64url.js";
import { utf8 } from "../../wire/encode.js";
import { owned } from "../../wire/seal.js";
import { type Entry, type Jwk, find, settles } from "./entry.js";
import { VerifyError } from "./error.js";
import { fetchEntry } from "./fetch.js";
import type { Verified } from "./verified.js";

/** The algorithms a key set can check — rule 2 — and how WebCrypto checks each. */
const ASYMMETRIC: { readonly [alg: string]: { readonly import: AlgorithmIdentifier | RsaHashedImportParams | EcKeyImportParams; readonly verify: AlgorithmIdentifier | RsaPssParams | EcdsaParams } } = {
  RS256: { import: { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, verify: { name: "RSASSA-PKCS1-v1_5" } },
  RS384: { import: { name: "RSASSA-PKCS1-v1_5", hash: "SHA-384" }, verify: { name: "RSASSA-PKCS1-v1_5" } },
  RS512: { import: { name: "RSASSA-PKCS1-v1_5", hash: "SHA-512" }, verify: { name: "RSASSA-PKCS1-v1_5" } },
  PS256: { import: { name: "RSA-PSS", hash: "SHA-256" }, verify: { name: "RSA-PSS", saltLength: 32 } },
  PS384: { import: { name: "RSA-PSS", hash: "SHA-384" }, verify: { name: "RSA-PSS", saltLength: 48 } },
  PS512: { import: { name: "RSA-PSS", hash: "SHA-512" }, verify: { name: "RSA-PSS", saltLength: 64 } },
  ES256: { import: { name: "ECDSA", namedCurve: "P-256" }, verify: { name: "ECDSA", hash: "SHA-256" } },
  ES384: { import: { name: "ECDSA", namedCurve: "P-384" }, verify: { name: "ECDSA", hash: "SHA-384" } },
  EdDSA: { import: { name: "Ed25519" }, verify: { name: "Ed25519" } },
};

/** The algorithms a JWT header may name that no key set checks: the shared-secret ones. */
const SYMMETRIC = new Set(["HS256", "HS384", "HS512"]);

/** The leeway, in seconds, `exp` is checked with. */
const LEEWAY = 60;

/** One issuer's place in the cache: its entry, and the turn a refresh of it takes. */
interface Slot {
  entry: Entry | null;
  turn: Promise<unknown>;
}

/**
 * Every issuer's key set, as far as it has been fetched: the cache a
 * verification takes — see the rules. One entry per issuer, each
 * refreshed in its own turn, apart from the others. Every fetch
 * follows no redirect.
 */
export class KeySets {
  readonly #slots = new Map<string, Slot>();
  /** How long a key set is held, in seconds, where its issuer names no `max-age`. */
  readonly lifetime: number;

  /** An empty cache, whose key sets are held for `lifetime` seconds where the issuer names no `max-age`. */
  constructor(lifetime: number) {
    this.lifetime = lifetime;
  }

  /**
   * `token`, an access token bound to a key, judged: its issuer
   * accepted by `trusted`, its signature that issuer's, it unexpired,
   * its `aud` holding `audience` where one is given, and its `cnf`
   * naming a key's thumbprint, else `unbound`.
   */
  async verify(token: string, trusted: (issuer: string) => boolean, audience: string | null): Promise<Verified> {
    const issuer = claims(token)?.iss;
    if (issuer === null || issuer === undefined) {
      throw new VerifyError({ kind: "malformed" });
    }
    if (!trusted(issuer)) {
      throw new VerifyError({ kind: "untrusted", issuer });
    }
    const header = segment(token, 0);
    if (typeof header !== "object" || header === null) {
      throw new VerifyError({ kind: "malformed" });
    }
    const { alg, kid } = header as { alg?: unknown; kid?: unknown };
    if (typeof alg !== "string") {
      throw new VerifyError({ kind: "malformed" });
    }
    const algorithm = ASYMMETRIC[alg];
    if (algorithm === undefined) {
      throw new VerifyError(SYMMETRIC.has(alg) ? { kind: "algorithm", alg } : { kind: "malformed" });
    }
    if (typeof kid !== "string") {
      throw new VerifyError({ kind: "malformed" });
    }
    const keys = await this.#keys(issuer, kid);
    const jwk = find(keys, kid);
    if (jwk === undefined) {
      throw new VerifyError({ kind: "unknown_key", issuer, kid });
    }
    const invalid = (why: string, cause?: unknown) => new VerifyError({ kind: "invalid", why }, cause);
    const parts = token.split(".");
    const signature = parts.length === 3 ? decodeBase64url(parts[2] as string, true) : null;
    if (signature === null) {
      throw invalid("the token is no signed JWT");
    }
    let verifying: CryptoKey;
    try {
      const { alg: _alg, key_ops: _ops, use: _use, ext: _ext, ...bare } = jwk as { [member: string]: unknown };
      verifying = await crypto.subtle.importKey("jwk", bare as JsonWebKey, algorithm.import, false, ["verify"]);
    } catch (error) {
      throw invalid("the issuer's key is not one of the token's algorithm", error);
    }
    const checked = await crypto.subtle.verify(algorithm.verify, verifying, owned(signature), owned(utf8(`${parts[0]}.${parts[1]}`))).catch(() => false);
    if (!checked) {
      throw invalid("InvalidSignature");
    }
    const payload = segment(token, 1) as { [claim: string]: unknown } | null;
    if (typeof payload !== "object" || payload === null) {
      throw invalid("the token's claims are no JSON object");
    }
    const { iss, sub, exp, aud } = payload;
    if (exp === undefined || iss === undefined || sub === undefined) {
      throw invalid("MissingRequiredClaim");
    }
    if (typeof exp !== "number" || !Number.isInteger(exp)) {
      throw invalid("the token's `exp` is no integer");
    }
    if (exp < Math.floor(Date.now() / 1000) - LEEWAY) {
      throw invalid("ExpiredSignature");
    }
    if (iss !== issuer) {
      throw invalid("InvalidIssuer");
    }
    if (typeof sub !== "string") {
      throw invalid("the token's `sub` is no string");
    }
    if (audience !== null) {
      const held = typeof aud === "string" ? [aud] : Array.isArray(aud) ? aud : null;
      if (held === null || !held.includes(audience)) {
        throw invalid("InvalidAudience");
      }
    }
    const thumbprint = thumbprintOf(claims(token)?.cnf);
    if (thumbprint === null) {
      throw new VerifyError({ kind: "unbound" });
    }
    return { issuer, subject: sub, expires: exp, thumbprint };
  }

  /** The issuer's slot, made empty where there is none. */
  #slot(issuer: string): Slot {
    let slot = this.#slots.get(issuer);
    if (slot === undefined) {
      slot = { entry: null, turn: Promise.resolve() };
      this.#slots.set(issuer, slot);
    }
    return slot;
  }

  /**
   * `issuer`'s keys, as they stand for `kid` — rule 3: the entry used
   * where it settles `kid`; else, in the issuer's turn, the entry
   * looked at again, and only then a fetch, the entry replaced.
   */
  async #keys(issuer: string, kid: string): Promise<readonly Jwk[]> {
    const slot = this.#slot(issuer);
    if (slot.entry !== null && settles(slot.entry, kid, performance.now())) {
      return slot.entry.keys;
    }
    const mine = slot.turn.then(async () => {
      if (slot.entry !== null && settles(slot.entry, kid, performance.now())) {
        return slot.entry.keys;
      }
      const entry = await fetchEntry(issuer, this.lifetime);
      slot.entry = entry;
      return entry.keys;
    });
    slot.turn = mine.catch(() => undefined);
    return mine;
  }
}
