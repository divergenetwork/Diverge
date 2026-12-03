// The path of an exposure: the last part of its URL.

/**
 * Whether `path` is one an exposure may have. The rules:
 *
 * 1. It is not empty.
 * 2. Every character of it is an ASCII letter, an ASCII digit, `-`,
 *    `.`, `_` or `~`. It therefore holds no `/`, and is exactly one
 *    segment of a URL's path, written as it is with nothing escaped.
 * 3. It is neither `.` nor `..`.
 *
 * A `run` whose path is not valid is answered `{"kind":"invalid"}`,
 * and nothing is exposed.
 */
export function valid(path: string): boolean {
  // Rules 1 and 2.
  if (!/^[A-Za-z0-9._~-]+$/.test(path)) {
    return false;
  }
  // Rule 3.
  return path !== "." && path !== "..";
}
