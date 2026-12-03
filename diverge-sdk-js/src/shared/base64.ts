// Bytes as JSON: standard base64, padded.
//
// What every JSON form of the package's that carries raw bytes writes
// them as — a command's output, a message's body.

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

const INDEX: ReadonlyMap<string, number> = new Map([...ALPHABET].map((character, index) => [character, index]));

/** The bytes as one string of standard base64, padded. */
export function serialize(bytes: Uint8Array): string {
  let out = "";
  for (let at = 0; at < bytes.length; at += 3) {
    const a = bytes[at] ?? 0;
    const b = bytes[at + 1] ?? 0;
    const c = bytes[at + 2] ?? 0;
    const triple = (a << 16) | (b << 8) | c;
    out += ALPHABET[(triple >> 18) & 63];
    out += ALPHABET[(triple >> 12) & 63];
    out += at + 1 < bytes.length ? ALPHABET[(triple >> 6) & 63] : "=";
    out += at + 2 < bytes.length ? ALPHABET[triple & 63] : "=";
  }
  return out;
}

/**
 * One string of standard base64, padded, as the bytes it says. A
 * string that is not — a length that is not a multiple of four, a
 * character outside the alphabet, padding anywhere but the end, or
 * trailing bits that are not zero — throws a `RangeError`, as the Rust
 * refuses to deserialize it.
 */
export function deserialize(text: string): Uint8Array {
  if (text.length % 4 !== 0) {
    throw new RangeError("base64 is not a multiple of four characters");
  }
  const padding = text.endsWith("==") ? 2 : text.endsWith("=") ? 1 : 0;
  const out = new Uint8Array((text.length / 4) * 3 - padding);
  let written = 0;
  for (let at = 0; at < text.length; at += 4) {
    const last = at + 4 === text.length;
    const sextets: number[] = [];
    for (let offset = 0; offset < 4; offset += 1) {
      const character = text[at + offset] as string;
      if (character === "=") {
        if (!last || offset < 4 - padding) {
          throw new RangeError("base64 padding is not at the end");
        }
        sextets.push(0);
        continue;
      }
      const value = INDEX.get(character);
      if (value === undefined) {
        throw new RangeError(`\`${character}\` is not a base64 character`);
      }
      sextets.push(value);
    }
    const triple = ((sextets[0] as number) << 18) | ((sextets[1] as number) << 12) | ((sextets[2] as number) << 6) | (sextets[3] as number);
    const bytes = [(triple >> 16) & 0xff, (triple >> 8) & 0xff, triple & 0xff];
    const keep = last ? 3 - padding : 3;
    if (last && padding > 0 && (padding === 2 ? triple & 0xffff : triple & 0xff) !== 0) {
      throw new RangeError("base64 has trailing bits that are not zero");
    }
    for (let index = 0; index < keep; index += 1) {
      out[written] = bytes[index] as number;
      written += 1;
    }
  }
  return out;
}
