// A request to an issuer's token or device endpoint, and its answer.

import { z } from "zod";
import { IdentityError } from "./error.js";
import type { Key } from "./key.js";
import { HEADER, NONCE, proof } from "./proof.js";

/** A token endpoint's answer, RFC 6749 §5.1. */
export const Tokens = z.object({
  /** The access token. */
  access_token: z.string(),
  /** The seconds it is good for. */
  expires_in: z.number().int().nonnegative().nullish(),
  /** A refresh token, new or rotated. */
  refresh_token: z.string().nullish(),
  /** The ID token. */
  id_token: z.string().nullish(),
  /** The scope granted, where it differs from the one asked. */
  scope: z.string().nullish(),
});
export type Tokens = z.infer<typeof Tokens>;

/** An endpoint's refusal, RFC 6749 §5.2. */
export const Refusal = z.object({
  /** The error code. */
  error: z.string(),
  /** What the issuer says went wrong. */
  error_description: z.string().nullish(),
});
export type Refusal = z.infer<typeof Refusal>;

/** What an endpoint answered: `T` with a success status, or a refusal with another. */
export type Answer<T> = { readonly answered: T } | { readonly refused: Refusal };

/** The refusal an issuer answers a proof that lacks the nonce it wants, RFC 9449 §8. */
const USE_NONCE = "use_dpop_nonce";

/**
 * POST `form` to `url`, form-encoded, and read the answer: a success
 * status as `schema`, any other as a `Refusal`. A body that is neither
 * is `answer`, with the status and the body. No redirect is followed.
 * The rules:
 *
 * 1. **With a key, a proof.** Where `key` is given the request carries
 *    a `DPoP` header: a `proof` for this request, signed with the key.
 * 2. **A nonce asked for is given, once.** An issuer that refuses the
 *    request as `use_dpop_nonce` and names a nonce in its `DPoP-Nonce`
 *    header is asked again, once, with a new proof carrying that nonce.
 */
export async function post<T>(url: string, form: ReadonlyArray<readonly [string, string]>, key: Key | null, schema: z.ZodType<T>): Promise<Answer<T>> {
  let nonce: string | null = null;
  for (;;) {
    const headers: Record<string, string> = { "content-type": "application/x-www-form-urlencoded" };
    // Rule 1.
    if (key !== null) {
      headers[HEADER] = await proof(key, url, nonce);
    }
    let status: number;
    let wanted: string | null;
    let body: string;
    try {
      const response = await fetch(url, { method: "POST", headers, body: new URLSearchParams(form.map(([name, value]) => [name, value])).toString(), redirect: "manual" });
      status = response.status;
      wanted = response.headers.get(NONCE);
      body = await response.text();
    } catch (error) {
      throw new IdentityError({ kind: "http" }, error);
    }
    const unread = () => new IdentityError({ kind: "answer", url, status, body });
    let value: unknown;
    try {
      value = JSON.parse(body) as unknown;
    } catch {
      throw unread();
    }
    if (status >= 200 && status < 300) {
      const parsed = schema.safeParse(value);
      if (!parsed.success) {
        throw unread();
      }
      return { answered: parsed.data };
    }
    const refusal = Refusal.safeParse(value);
    if (!refusal.success) {
      throw unread();
    }
    // Rule 2.
    if (key !== null && nonce === null && refusal.data.error === USE_NONCE && wanted !== null) {
      nonce = wanted;
      continue;
    }
    return { refused: refusal.data };
  }
}
