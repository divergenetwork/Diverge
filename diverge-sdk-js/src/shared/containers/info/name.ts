// What an image may call itself.

import { z } from "zod";

/** The most bytes an image's name holds. */
export const NAME_BYTES = 128;

/**
 * Runs of `a` to `z`, `A` to `Z` and `0` to `9`, joined by
 * separators, each `.`, `_`, `__`, or one or more `-`, with no
 * separator first or last.
 */
const RUNS = /^[a-zA-Z0-9]+(?:(?:__|[._]|-+)[a-zA-Z0-9]+)*$/;

/**
 * An image's name, which is what one path component of an OCI
 * repository name may be, but that its letters may be capitals: 1 to
 * `NAME_BYTES` bytes, of runs of `a` to `z`, `A` to `Z` and `0` to
 * `9` joined by `.`, `_`, `__` or one or more `-`, neither beginning
 * nor ending with one of those. Every character of
 * such a name is one byte, so its length is its bytes.
 */
export const Name = z.string().refine((name) => name.length <= NAME_BYTES && RUNS.test(name));
export type Name = z.infer<typeof Name>;

/**
 * Whether `name` may be an image's name. It is what one path
 * component of an OCI repository name may be, but that its letters
 * may be capitals. The rules:
 *
 * 1. It is 1 to `NAME_BYTES` bytes long.
 * 2. It is runs of `a` to `z`, `A` to `Z` and `0` to `9`, joined by
 *    separators. No other byte is in it: no space, nothing that is
 *    not ASCII.
 * 3. A separator is `.`, `_`, `__`, or one or more `-`.
 * 4. It neither begins nor ends with a separator.
 *
 * Case is kept and is told apart: `Agent` and `agent` are two names.
 */
export function named(name: string): boolean {
  return name.length >= 1 && name.length <= NAME_BYTES && RUNS.test(name);
}

/**
 * Whether `name` may be a registry's namespace or repository: one
 * path component of an OCI repository name. It is an image's name by
 * every rule of `named`, and one more:
 *
 * 5. It has no capital: its letters are `a` to `z` alone, as OCI
 *    requires of a repository.
 */
export function named_lowercase(name: string): boolean {
  return named(name) && !/[A-Z]/.test(name);
}
