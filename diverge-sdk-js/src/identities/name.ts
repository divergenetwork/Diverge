// Which identity, and where it is.

import { join } from "node:path";
import { z } from "zod";
import { encode } from "./encode.js";

/** An identity: one subject at one issuer. */
export const Name = z.object({
  /** The issuer identifier, exactly as its discovery document gives it: every token's `iss`. */
  issuer: z.string(),
  /** The subject: every token's `sub`. */
  subject: z.string(),
});
export type Name = z.infer<typeof Name>;

/** `name` as the Rust's `Display` writes it: `` `subject` at `issuer` ``. */
export function nameText(name: Name): string {
  return `\`${name.subject}\` at \`${name.issuer}\``;
}

/** Whether `a` and `b` are one identity. */
export function sameName(a: Name, b: Name): boolean {
  return a.issuer === b.issuer && a.subject === b.subject;
}

/** The order the Rust's derived `Ord` sorts names in: by issuer, then subject. */
export function compareNames(a: Name, b: Name): number {
  return compare(a.issuer, b.issuer) || compare(a.subject, b.subject);
}

/** `a` against `b`, by their UTF-8 bytes, as Rust compares strings. */
function compare(a: string, b: string): number {
  const left = new TextEncoder().encode(a);
  const right = new TextEncoder().encode(b);
  for (let at = 0; at < Math.min(left.length, right.length); at++) {
    const difference = (left[at] as number) - (right[at] as number);
    if (difference !== 0) {
      return difference;
    }
  }
  return left.length - right.length;
}

/** The files of one identity. */
export interface Paths {
  /** The issuer's folder. */
  readonly folder: string;
  /** The identity: `<subject>.json`. */
  readonly record: string;
  /** Its lock: `<subject>.lock`. */
  readonly lock: string;
  /** Where a write is staged before it is renamed over the record: `.<subject>.json.writing`. */
  readonly staging: string;
  /** The identity's key on this host: `<subject>.key`. */
  readonly key: string;
  /** Where the key is staged before it is renamed over the key: `.<subject>.key.writing`. */
  readonly key_staging: string;
}

/** The files of `name`, under the identities' folder `folder`. */
export function paths(folder: string, name: Name): Paths {
  const issuer = join(folder, encode(name.issuer));
  const subject = encode(name.subject);
  return {
    folder: issuer,
    record: join(issuer, `${subject}.json`),
    lock: join(issuer, `${subject}.lock`),
    staging: join(issuer, `.${subject}.json.writing`),
    key: join(issuer, `${subject}.key`),
    key_staging: join(issuer, `.${subject}.key.writing`),
  };
}
