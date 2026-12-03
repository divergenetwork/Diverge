// A name, made safe for a path.

import { encode } from "./encode.js";

/**
 * `name` as one folder's or one file's name on every platform: the
 * encoding an identity's own folder and file are named by — every byte
 * but `A–Z a–z 0–9 - . _ ~` as `%XX`, and a name Windows reserves, or a
 * trailing `.`, escaped too. Distinct names give distinct results, so
 * a program that keeps something per identity may name it by its
 * issuer's and its subject's `pathName`. The Rust's `path_name`.
 */
export function pathName(name: string): string {
  return encode(name);
}
