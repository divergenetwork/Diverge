// A key's thumbprint.

import { utf8 } from "../encode.js";
import { owned } from "../seal.js";

/** `bytes` as unpadded base64url. */
function base64url(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }
  return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

/**
 * The RFC 7638 SHA-256 thumbprint of the ML-DSA-87 public key `key`:
 * the SHA-256 of the key as a JSON Web Key of RFC 9964 with its
 * required members alone, in lexicographic order and with nothing
 * between them —
 *
 *     {"alg":"ML-DSA-87","kty":"AKP","pub":"<pub>"}
 *
 * — `pub` the key's 2592 bytes as unpadded base64url. It is what a
 * token bound to the key carries as `cnf.jkt`, there as unpadded
 * base64url, RFC 9449 §6.1; an end computes it over the key the other
 * end sent and holds it against the one the other end's token names.
 */
export async function thumbprint(key: Uint8Array): Promise<Uint8Array> {
  const canonical = `{"alg":"ML-DSA-87","kty":"AKP","pub":"${base64url(key)}"}`;
  return new Uint8Array(await crypto.subtle.digest("SHA-256", owned(utf8(canonical))));
}
