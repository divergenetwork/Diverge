// Whether a path is one of names.

/**
 * Whether every component of `path` is a name: not empty, not `.` or
 * `..`, and holding no `/` and no NUL. The rule every path in this
 * protocol answers to, a mount's included: a provider descends names
 * and never resolves a path, so a component that is not a name is
 * not an instruction it could follow, and is refused before anything
 * is looked at. An empty path passes — it is the root — and whether
 * the root is allowed is the endpoint's to say.
 */
export function ok(path: readonly string[]): boolean {
  return path.every((name) => name !== "" && name !== "." && name !== ".." && !name.includes("/") && !name.includes("\0"));
}
