// An account's tokens, and keeping them good.

import { z } from "zod";
import { post } from "./device.js";
import { AccountError } from "./error.js";
import type { Issuer, Which } from "./issuer.js";
import { Answered } from "./answered.js";
import { claims } from "./who.js";

/** The seconds before its expiry a token is renewed at. */
export const EARLY = 60;

/**
 * What an account's issuer answered its login, and every renewal since:
 * the account itself, wherever it is kept. Absent values are `null` in
 * the file, as the Rust writes them.
 */
export const Tokens = z.object({
  /** The access token. */
  access_token: z.string().nullish(),
  /** When the access token expires, in seconds since the Unix epoch, where the issuer said. */
  access_expires: z.number().int().nullish(),
  /** The refresh token, where the issuer answered one. */
  refresh_token: z.string().nullish(),
  /** The ID token, where the issuer answered one. */
  id_token: z.string().nullish(),
});
export type Tokens = z.infer<typeof Tokens>;

/**
 * The token, `which` of the two, where there is one good for longer
 * than `EARLY` from `now`:
 *
 * 1. **The access token** expires when the issuer said it would; one
 *    given no expiry — GitHub's — does not expire.
 * 2. **The ID token** expires at its own `exp`; one with none is not
 *    good.
 */
export function good(tokens: Tokens, which: Which, now: number): string | null {
  const bound = now + EARLY;
  if (which === "access") {
    const token = tokens.access_token;
    if (token === null || token === undefined) {
      return null;
    }
    const expires = tokens.access_expires;
    return expires === null || expires === undefined || expires > bound ? token : null;
  }
  const token = tokens.id_token;
  if (token === null || token === undefined) {
    return null;
  }
  const exp = claims(token)?.["exp"];
  return typeof exp === "number" && Number.isInteger(exp) && exp > bound ? token : null;
}

/**
 * Renew `tokens` at `issuer`, at `now`, in place: the refresh token
 * spent at the issuer's token endpoint, RFC 6749 §6, and what was
 * answered taken in. No refresh token, and an answer with no access
 * token, are `refused`. Nothing is written here: the caller holds its
 * store's lock, and keeps what this leaves.
 */
export async function renew(tokens: Tokens, issuer: Issuer, now: number): Promise<void> {
  const refused = (code: string) => new AccountError({ kind: "refused", code, description: null });
  const refreshToken = tokens.refresh_token;
  if (refreshToken === null || refreshToken === undefined) {
    throw refused("no_refresh_token");
  }
  const form: Array<readonly [string, string]> = [
    ["grant_type", "refresh_token"],
    ["refresh_token", refreshToken],
    ["client_id", issuer.client_id],
  ];
  if (issuer.client_secret !== null) {
    form.push(["client_secret", issuer.client_secret]);
  }
  const answer = await post(issuer.token_endpoint, form, Answered);
  if ("refused" in answer) {
    throw new AccountError({ kind: "refused", code: answer.refused.code, description: answer.refused.description });
  }
  const answered = answer.answered;
  if (answered.access_token === null || answered.access_token === undefined) {
    throw refused("no_access_token");
  }
  tokens.access_token = answered.access_token;
  tokens.access_expires = answered.expires_in === null || answered.expires_in === undefined ? null : now + answered.expires_in;
  if (answered.id_token !== null && answered.id_token !== undefined) {
    tokens.id_token = answered.id_token;
  }
  if (answered.refresh_token !== null && answered.refresh_token !== undefined) {
    tokens.refresh_token = answered.refresh_token;
  }
}
