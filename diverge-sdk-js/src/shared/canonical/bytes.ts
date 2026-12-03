// A value's canonical bytes: what is hashed.

import { serdeJson } from "../../wire/encode.js";
import { sortObjectKeys } from "./sort.js";

const ENCODER = new TextEncoder();

/**
 * The value as compact JSON with every object key sorted at every
 * depth: the bytes every id that is a hash is the SHA-256 of. The
 * value is one already stripped of its absent members, as a parsed
 * schema's output is; `undefined` members are not written, as serde
 * skips them.
 *
 * Written as `serde_json` writes the Rust's `serde_json::Value`, byte
 * for byte — `wire.encode.serdeJson` — and not as `JSON.stringify`
 * does, since the two differ on numbers and an id must be one on both
 * sides. The rules for a number, which is what JavaScript reads back
 * from the JSON a Rust `Value` would read the same text into:
 *
 * 1. **An integer** — a whole number within the 64-bit range, which
 *    the Rust reads as a `u64` or an `i64` — is its decimal digits:
 *    `2`, never `2.0`, `100000000000000000000` never being one.
 * 2. **Negative zero** is the Rust's `-0.0`: `serde_json` reads `-0`
 *    as a float, to keep its sign.
 * 3. **Any other finite number** is the Rust's `f64`, written as `ryu`
 *    writes one: the shortest digits that read back to it, plain with
 *    `.0` where the decimal point falls within the first sixteen digits
 *    (`1e15` is `1000000000000000.0`), plain with leading zeros down to
 *    `0.00001`, and otherwise in exponent form with no `+` and no `.0`
 *    on a single digit (`1e16`, `1e21`, `1.5e-7`) — where JavaScript
 *    writes `1e+21` and `0.000001`.
 * 4. **A non-finite number** is `null`, as `serde_json` makes one.
 *
 * Strings are as `JSON.stringify` writes them, which is `serde_json`'s
 * escaping exactly: `\"`, `\\`, the short escapes `\b \f \n \r \t`, any
 * other control character as `\u00xx` in lowercase, and nothing else.
 */
export function bytes(value: unknown): Uint8Array {
  return ENCODER.encode(serdeJson(sortObjectKeys(value)));
}

/** The lowercase hexadecimal SHA-256 of `value`'s canonical bytes. */
export async function sha256(value: unknown): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", bytes(value) as Uint8Array<ArrayBuffer>);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}
