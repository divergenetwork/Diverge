// The cache, and verifying a token by it.

import { z } from "zod";
import { Confirmation, claims, now, thumbprintOf } from "../claims.js";
import { decodeBase64url } from "../base64url.js";
import { utf8 } from "../../wire/encode.js";
import { SIGNATURE_LEN } from "../../wire/frame/auth.js";
import { verify } from "../../wire/handshake/transcript.js";
import { type Entry, settles } from "./entry.js";
import { VerifyError } from "./error.js";
import { fetchEntry } from "./fetch.js";
import { type KeySet, find, mlDsa87 } from "./set.js";
import type { Verified } from "./verified.js";

/** The one algorithm a key set checks — rule 2. */
const ALG = "ML-DSA-87";

/** The leeway, in seconds, `exp` is checked with. */
const LEEWAY = 60;

/** A token's header, as far as it is read. */
const Header = z.object({ alg: z.string(), kid: z.string().nullish() });

/** The claims a verified token is answered by, and checked by: `aud` one audience, or several. */
const Checked = z.object({
  iss: z.string(),
  sub: z.string(),
  exp: z.number().int(),
  aud: z.union([z.string(), z.array(z.string())]).nullish(),
  cnf: Confirmation.nullish(),
});

/** The JSON `part` is as unpadded base64url, or `undefined` where it is not that, or not JSON. */
function json(part: string): unknown {
  const bytes = decodeBase64url(part, false);
  if (bytes === null) {
    return undefined;
  }
  try {
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)) as unknown;
  } catch {
    return undefined;
  }
}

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
   * `token`, an access token bound to a key, judged — see the rules: its
   * issuer accepted by `trusted`, its signature that issuer's, it
   * unexpired, its `aud` holding `audience` where one is given, and its
   * `cnf` naming a key's thumbprint, else `unbound`. The answer is who
   * it names, and that thumbprint.
   */
  async verify(token: string, trusted: (issuer: string) => boolean, audience: string | null): Promise<Verified> {
    const issuer = claims(token)?.iss;
    if (issuer === null || issuer === undefined) {
      throw new VerifyError({ kind: "malformed" });
    }
    if (!trusted(issuer)) {
      throw new VerifyError({ kind: "untrusted", issuer });
    }
    // Rule 2: three parts, the header JSON.
    const parts = token.split(".");
    if (parts.length !== 3) {
      throw new VerifyError({ kind: "malformed" });
    }
    const [header, payload, signed] = parts as [string, string, string];
    const read = Header.safeParse(json(header));
    if (!read.success) {
      throw new VerifyError({ kind: "malformed" });
    }
    if (read.data.alg !== ALG) {
      throw new VerifyError({ kind: "algorithm", alg: read.data.alg });
    }
    const kid = read.data.kid;
    if (kid === null || kid === undefined) {
      throw new VerifyError({ kind: "malformed" });
    }
    // Rules 3 to 6.
    const keys = await this.#keys(issuer, kid);
    const jwk = find(keys, kid);
    if (jwk === undefined) {
      throw new VerifyError({ kind: "unknown_key", issuer, kid });
    }
    // Rule 7.
    const invalid = (why: string) => new VerifyError({ kind: "invalid", why });
    const key = mlDsa87(jwk);
    if (key === null) {
      throw invalid(`the key \`${kid}\` is not an ML-DSA-87 key`);
    }
    const signature = decodeBase64url(signed, false);
    if (signature === null || signature.length !== SIGNATURE_LEN) {
      throw invalid("the signature is not an ML-DSA-87 signature as base64url");
    }
    if (!verify(key, utf8(`${header}.${payload}`), signature)) {
      throw invalid("the signature is not the key's");
    }
    const bytes = decodeBase64url(payload, false);
    if (bytes === null) {
      throw invalid("the payload is not base64url");
    }
    let parsed: unknown;
    try {
      parsed = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)) as unknown;
    } catch (error) {
      throw invalid(`the claims are not those required: ${error instanceof Error ? error.message : String(error)}`);
    }
    const checked = Checked.safeParse(parsed);
    if (!checked.success) {
      throw invalid(`the claims are not those required: ${checked.error.message}`);
    }
    const { iss, sub, exp, aud, cnf } = checked.data;
    if (iss !== issuer) {
      throw invalid(`the issuer \`${iss}\` is not \`${issuer}\``);
    }
    if (exp < now() - LEEWAY) {
      throw invalid("the token has expired");
    }
    if (audience !== null) {
      if (aud === null || aud === undefined) {
        throw invalid("the token has no audience");
      }
      if (!(typeof aud === "string" ? aud === audience : aud.includes(audience))) {
        throw invalid(`the audience does not hold \`${audience}\``);
      }
    }
    // Rule 8.
    const thumbprint = thumbprintOf(cnf);
    if (thumbprint === null) {
      throw new VerifyError({ kind: "unbound" });
    }
    return { issuer: iss, subject: sub, expires: exp, thumbprint };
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
  async #keys(issuer: string, kid: string): Promise<KeySet> {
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
