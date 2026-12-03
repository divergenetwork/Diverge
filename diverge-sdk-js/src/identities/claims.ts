// What a JWT says, read without its signature checked.

import { z } from "zod";
import { THUMBPRINT_LEN } from "../wire/frame/auth.js";
import { decodeBase64url } from "./base64url.js";

/**
 * RFC 7800's `cnf`, as far as it is read: `jkt`, the RFC 7638 SHA-256
 * thumbprint of the key a token is bound to, RFC 9449 §6.1, as
 * unpadded base64url.
 */
export const Confirmation = z.object({ jkt: z.string().nullish() });
export type Confirmation = z.infer<typeof Confirmation>;

/** The claims read: the issuer, the subject, the expiry in seconds since the Unix epoch, and the key the token names. */
export const Claims = z.object({
  iss: z.string().nullish(),
  sub: z.string().nullish(),
  exp: z.number().int().nullish(),
  cnf: Confirmation.nullish(),
});
export type Claims = z.infer<typeof Claims>;

/** The thumbprint `cnf` names: its `jkt`, where that is thirty-two bytes as base64url; `null` for any other. */
export function thumbprintOf(cnf: Confirmation | null | undefined): Uint8Array | null {
  const jkt = cnf?.jkt;
  if (jkt === null || jkt === undefined) {
    return null;
  }
  const bytes = decodeBase64url(jkt, true);
  return bytes !== null && bytes.length === THUMBPRINT_LEN ? bytes : null;
}

/** The JSON of `jwt`'s segment `at`, base64url-decoded, or `null` where it is none. */
export function segment(jwt: string, at: number): unknown {
  const part = jwt.split(".")[at];
  if (part === undefined) {
    return null;
  }
  const bytes = decodeBase64url(part, true);
  if (bytes === null) {
    return null;
  }
  try {
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)) as unknown;
  } catch {
    return null;
  }
}

/**
 * The claims of `jwt`, its payload read and nothing checked; `null`
 * when it is no JWT. A token taken from the issuer's token endpoint
 * itself is read so, where nothing stands between the two but TLS; any
 * other token only for its `iss`, to choose the keys its signature is
 * then checked against.
 */
export function claims(jwt: string): Claims | null {
  const parsed = Claims.safeParse(segment(jwt, 1));
  return parsed.success ? parsed.data : null;
}

/** Whether `a` and `b` are the same bytes. */
export function sameBytes(a: Uint8Array, b: Uint8Array): boolean {
  return a.length === b.length && a.every((byte, at) => byte === b[at]);
}

/** Now, in whole seconds since the Unix epoch. */
export function now(): number {
  return Math.floor(Date.now() / 1000);
}
