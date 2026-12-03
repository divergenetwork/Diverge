// The proof a token request carries that its sender holds a key.

import { utf8 } from "../wire/encode.js";
import { encodeBase64url } from "./base64url.js";
import { now } from "./claims.js";
import type { Key } from "./key.js";

/** The header a proof is carried in, RFC 9449 §4.1. */
export const HEADER = "DPoP";

/** The header an issuer answers the nonce it wants in, RFC 9449 §8. */
export const NONCE = "DPoP-Nonce";

/** The algorithm every proof here is signed with: ECDSA over P-256 with SHA-256. */
export const ALG = "ES256";

/**
 * A proof of possession for one `POST` to `url`, RFC 9449 §4.2 — DPoP
 * — signed with `key`, as the Rust makes one:
 *
 * 1. **The header.** `typ` is `dpop+jwt`, `alg` is `ES256`, and `jwk`
 *    is the key's public half.
 * 2. **The claims.** `jti`, sixteen random bytes as unpadded base64url;
 *    `htm`, `POST`; `htu`, `url`; `iat`, now; and `nonce` where the
 *    issuer asked for one.
 * 3. **The signature.** A JWS in the compact form, the signature the
 *    32 bytes of `r` then the 32 bytes of `s`, as unpadded base64url.
 * 4. **One request each.**
 */
export async function proof(key: Key, url: string, nonce: string | null): Promise<string> {
  const jti = crypto.getRandomValues(new Uint8Array(16));
  const header = `{"typ":"dpop+jwt","alg":"${ALG}","jwk":${key.jwk()}}`;
  const claims: Record<string, string | number> = { htm: "POST", htu: url, iat: now(), jti: encodeBase64url(jti) };
  if (nonce !== null) {
    claims["nonce"] = nonce;
  }
  const signed = `${encodeBase64url(utf8(header))}.${encodeBase64url(utf8(JSON.stringify(claims)))}`;
  const signature = await key.sign(utf8(signed));
  return `${signed}.${encodeBase64url(signature)}`;
}
