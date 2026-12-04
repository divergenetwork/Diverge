// What both ends sign, and draw their keys under.

import { ml_dsa87 } from "@noble/post-quantum/ml-dsa.js";
import { CIPHERTEXT_LEN, ENCAPSULATION_KEY_LEN, EXCHANGE_LEN, PUBLIC_KEY_LEN, SIGNATURE_LEN } from "../frame/auth.js";
import { utf8 } from "../encode.js";
import { KEY_LEN, Seal, owned } from "../seal.js";

/** What a transcript begins with. */
const LABEL = utf8("diverge handshake");

/** The info the connector's sending key is drawn under. */
const CONNECTOR = utf8("diverge connector");

/** The info the connectee's sending key is drawn under. */
const CONNECTEE = utf8("diverge connectee");

/** Which end signs: the connector's byte is `0`, the connectee's `1`. */
export type Role = "connector" | "connectee";

/**
 * The handshake's transcript — see the rules in `index.ts`: the
 * label, the connector's two one-time keys, the connectee's one-time
 * key and its ciphertext, and both tokens, each behind its length, a
 * `u32`, big-endian. The identity keys are not in it: each token
 * names its own, by thumbprint.
 */
export function transcript(
  connectorExchange: Uint8Array,
  encapsulation: Uint8Array,
  connecteeExchange: Uint8Array,
  ciphertext: Uint8Array,
  connectorToken: string,
  connecteeToken: string,
): Uint8Array {
  const tokens = [utf8(connectorToken), utf8(connecteeToken)];
  const fixed = LABEL.length + 2 * EXCHANGE_LEN + ENCAPSULATION_KEY_LEN + CIPHERTEXT_LEN;
  const out = new Uint8Array(fixed + 8 + (tokens[0] as Uint8Array).length + (tokens[1] as Uint8Array).length);
  const view = new DataView(out.buffer);
  let at = 0;
  for (const part of [LABEL, connectorExchange, encapsulation, connecteeExchange, ciphertext]) {
    out.set(part, at);
    at += part.length;
  }
  for (const token of tokens) {
    view.setUint32(at, token.length, false);
    out.set(token, at + 4);
    at += 4 + token.length;
  }
  return out;
}

/** What `role` signs: the transcript, then its byte. */
export function signed(transcript: Uint8Array, role: Role): Uint8Array {
  const out = new Uint8Array(transcript.length + 1);
  out.set(transcript, 0);
  out[transcript.length] = role === "connector" ? 0 : 1;
  return out;
}

/**
 * Whether `signature` is `role`'s over `transcript`, by the ML-DSA-87
 * public key `key`: FIPS 204 Algorithm 3, `ML-DSA.Verify`, with the
 * empty context. The rules:
 *
 * 1. A signature whose encoding FIPS 204 Algorithm 27 rejects — a
 *    malformed hint, or a response out of its bound — is no signature.
 * 2. Any other is checked against the key, whose every encoding of
 *    `PUBLIC_KEY_LEN` bytes is a key.
 */
export function proven(transcript: Uint8Array, role: Role, key: Uint8Array, signature: Uint8Array): boolean {
  return verify(key, signed(transcript, role), signature);
}

/**
 * Whether `signature` is the ML-DSA-87 signature of `message` by the
 * public key `key`, pure, with the empty context: FIPS 204 Algorithm
 * 3. The one check every ML-DSA-87 signature here is held to — a
 * handshake's, and a token's. A signer may hedge its signature with
 * fresh randomness or make it deterministically; the check does not
 * tell them apart. A key or a signature of another length signs
 * nothing.
 */
export function verify(key: Uint8Array, message: Uint8Array, signature: Uint8Array): boolean {
  if (key.length !== PUBLIC_KEY_LEN || signature.length !== SIGNATURE_LEN) {
    return false;
  }
  try {
    return ml_dsa87.verify(signature, message, key);
  } catch {
    return false;
  }
}

/**
 * The two directions the `shared` input key makes under `transcript`:
 * HKDF-SHA-384, RFC 5869, the salt the SHA-384 of the transcript, the
 * input key the joined shared secret — the ML-KEM-1024 secret, then
 * the X25519 secret — and thirty-two bytes under each of two infos:
 * `diverge connector`, the key of what the connector sends, and
 * `diverge connectee`, the key of what the connectee sends.
 */
export async function seals(transcript: Uint8Array, shared: Uint8Array): Promise<{ connector: Seal; connectee: Seal }> {
  const [connector, connectee] = await Promise.all([drawn(transcript, shared, CONNECTOR), drawn(transcript, shared, CONNECTEE)]);
  return { connector: await Seal.of(connector), connectee: await Seal.of(connectee) };
}

/** The `KEY_LEN` bytes HKDF-SHA-384 draws under `info`, as `seals` draws them. */
export async function drawn(transcript: Uint8Array, shared: Uint8Array, info: Uint8Array): Promise<Uint8Array> {
  const salt = new Uint8Array(await crypto.subtle.digest("SHA-384", owned(transcript)));
  const input = await crypto.subtle.importKey("raw", owned(shared), "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-384", salt, info: owned(info) }, input, 8 * KEY_LEN));
}
