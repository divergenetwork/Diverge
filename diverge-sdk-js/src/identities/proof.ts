// The proof a token request carries that its sender holds a key.

import { utf8 } from "../wire/encode.js";
import { encodeBase64url } from "./base64url.js";
import { now } from "./claims.js";
import type { Key } from "./key.js";

/** The header a proof is carried in, RFC 9449 §4.1. */
export const HEADER = "DPoP";

/** The header an issuer answers the nonce it wants in, RFC 9449 §8. */
export const NONCE = "DPoP-Nonce";

/**
 * The algorithm every proof here is signed with, as an issuer names it
 * in `dpop_signing_alg_values_supported`: ML-DSA-87, FIPS 204, as RFC
 * 9964 names it.
 */
export const ALG = "ML-DSA-87";

/**
 * A proof of possession for one `POST` to `url`, RFC 9449 §4.2 — DPoP
 * — signed with `key`, as the Rust makes one. The rules:
 *
 * 1. **The header.** `typ` is `dpop+jwt`, `alg` is `ALG`, and `jwk` is
 *    the key's public half — see `Key.jwk`.
 * 2. **The claims.** `jti`, sixteen random bytes as unpadded
 *    base64url, new for every proof; `htm`, `POST`; `htu`, `url` as it
 *    is requested, which carries no query and no fragment; `iat`, now;
 *    and `nonce`, the one the issuer asked for, where it asked for one.
 * 3. **The signature.** A JWS in the compact form, RFC 7515 §3.1: the
 *    header and the claims, each as unpadded base64url, joined by a
 *    `.`, signed by the key, the signature — the 4627 bytes of the
 *    ML-DSA-87 signature, pure, with the empty context, as RFC 9964 has
 *    it — as unpadded base64url after another `.`.
 * 4. **One request each.** A proof is made for one request and sent
 *    with it; a request made again is made with a new proof.
 */
export async function proof(key: Key, url: string, nonce: string | null): Promise<string> {
  const jti = crypto.getRandomValues(new Uint8Array(16));
  const header = `{"typ":"dpop+jwt","alg":"${ALG}","jwk":${key.jwk()}}`;
  const claims: Record<string, string | number> = { jti: encodeBase64url(jti), htm: "POST", htu: url, iat: now() };
  if (nonce !== null) {
    claims["nonce"] = nonce;
  }
  const signed = `${encodeBase64url(utf8(header))}.${encodeBase64url(utf8(JSON.stringify(claims)))}`;
  const signature = await key.sign(utf8(signed));
  return `${signed}.${encodeBase64url(signature)}`;
}
