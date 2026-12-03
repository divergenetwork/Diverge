// base64url, as JWTs and JSON Web Keys write it.

/** `bytes` as unpadded base64url. */
export function encodeBase64url(bytes: Uint8Array): string {
  return Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength).toString("base64url");
}

/**
 * The bytes `text` is as base64url, or `null` where it is not:
 * `padding` says whether a trailing `=` is let pass, as JWT's readers
 * let it, or refused, as a key file's reader refuses it.
 */
export function decodeBase64url(text: string, padding: boolean): Uint8Array | null {
  const shape = padding ? /^[A-Za-z0-9_-]*={0,2}$/ : /^[A-Za-z0-9_-]*$/;
  if (!shape.test(text)) {
    return null;
  }
  const bare = text.replace(/=+$/, "");
  if (bare.length % 4 === 1) {
    return null;
  }
  return new Uint8Array(Buffer.from(bare, "base64url"));
}
