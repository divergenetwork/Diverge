// A remote daemon's record, by what it reaches and as whom.

import { z } from "zod";

/**
 * A remote daemon's record, by the hash of what it reaches and as whom:
 * the one way every relay, every agent's listing of another daemon's
 * tool, every key, reference and attestation, and every list filter and grant names a record. A
 * base62 string — `0-9A-Za-z`, the shortest form, one to eleven
 * characters — of a 64-bit value. The daemon computes it and answers
 * it on an add; this SDK carries it and never computes one. The rules
 * of the value:
 *
 * 1. What it covers. `daemon` and `identity`, and nothing else: no
 *    address, no description, no tags, no creator, no time.
 * 2. The digest. SHA-256 over the canonical bytes
 *    (`shared.canonical.bytes`) of one object of five members —
 *    `daemon`, `identity`, and `providers`, `ips` and `addresses`,
 *    each the empty list; the ID is its first eight bytes,
 *    big-endian.
 * 3. The three empty lists are hashed as they are. A record once
 *    carried three filters of the routes it might be reached by, and
 *    they were hashed here. None has them now. They stay in the
 *    digest, empty, so that the ID of two identities is what it was
 *    for a record that had no filter: a record made again is the
 *    record it was, and whatever named the one names the other.
 * 4. What it buys. The ID names the target. A record cannot be
 *    changed to reach another daemon, or as another account, under
 *    the same ID — its description, its address and its tags change
 *    — so a hop that resolves an ID resolves exactly the record the
 *    caller meant, or none.
 */
export const DaemonId = z.string().refine((text) => why(text) === null, { message: "a daemon id is one to eleven base62 digits, the shortest form, of a 64-bit value" });
export type DaemonId = z.infer<typeof DaemonId>;

/** How many base62 digits the largest 64-bit value takes. */
const DIGITS = 11;

/** Which way a string is no daemon ID. */
export type DaemonIdErrorKind = "empty" | "long" | "digit" | "leading_zero" | "overflow";

/**
 * A string that is no daemon ID: no characters; more than eleven; a
 * character that is no base62 digit; a leading zero on a value that is
 * not zero, which is not the shortest form; or a value above the
 * largest 64-bit one.
 */
export class DaemonIdError extends Error {
  /** Which. */
  readonly kind: DaemonIdErrorKind;

  constructor(kind: DaemonIdErrorKind) {
    super(
      kind === "empty"
        ? "a daemon id is empty"
        : kind === "long"
          ? `a daemon id is more than ${DIGITS} characters`
          : kind === "digit"
            ? "a daemon id holds a character that is not 0-9, A-Z or a-z"
            : kind === "leading_zero"
              ? "a daemon id has a leading zero"
              : "a daemon id is above the largest 64-bit value",
    );
    this.name = "DaemonIdError";
    this.kind = kind;
  }
}

/** Why `text` is no daemon ID, by the Rust's `FromStr` read in its order, or `null`. */
function why(text: string): DaemonIdErrorKind | null {
  if (text.length === 0) {
    return "empty";
  }
  if (text.length > DIGITS) {
    return "long";
  }
  if (text.length > 1 && text[0] === "0") {
    return "leading_zero";
  }
  let value = 0n;
  for (const character of text) {
    const code = character.charCodeAt(0);
    const digit =
      code >= 0x30 && code <= 0x39 ? code - 0x30 : code >= 0x41 && code <= 0x5a ? code - 0x41 + 10 : code >= 0x61 && code <= 0x7a ? code - 0x61 + 36 : -1;
    if (digit < 0) {
      return "digit";
    }
    value = value * 62n + BigInt(digit);
  }
  return value > 0xffffffffffffffffn ? "overflow" : null;
}

/** `text` as a daemon ID, or the `DaemonIdError` saying why it is none. */
export function parse(text: string): DaemonId {
  const kind = why(text);
  if (kind !== null) {
    throw new DaemonIdError(kind);
  }
  return text;
}

/**
 * The 64-bit value a daemon ID spells, which the Rust holds as the
 * `u64` inside its `DaemonId` and writes in decimal wherever it formats
 * that number and not the ID — an MCP session's key. A `bigint`, since
 * the value is a hash's first eight bytes and passes 2^53 in nearly
 * every ID. Throws the `DaemonIdError` for a string that is no ID.
 */
export function value(id: DaemonId): bigint {
  parse(id);
  let total = 0n;
  for (const character of id) {
    const code = character.charCodeAt(0);
    const digit = code <= 0x39 ? code - 0x30 : code <= 0x5a ? code - 0x41 + 10 : code - 0x61 + 36;
    total = total * 62n + BigInt(digit);
  }
  return total;
}
