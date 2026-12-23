// One tool an agent's record lists.

import { z } from "zod";
import { Remote } from "../../../../../reference/remote.js";

/** A tool of this civilization, as a `Listing` says it: the empty object. */
export const Here = z.strictObject({});
export type Here = z.infer<typeof Here>;

/**
 * One entry of an agent's `tools`: where the tool made from the
 * template the entry is keyed by runs. The empty object `{}` for a
 * tool of this civilization; or where on another civilization it is,
 * `{"civilization":…}`, `{"civilization":…,"route":[…]}` — a `Remote`. Untagged
 * JSON, told apart by its members: an object with any member that is
 * no `Remote`'s, or with a `route` and no `civilization`, does not decode.
 *
 * Whose a tool of this civilization is, is not said here: its template's
 * image says — the agent's own where its `scope` is `instance`, and
 * the one every agent shares where it is `template`.
 */
export const Listing = z.union([
  /** Another civilization's tool: see `Remote`. */
  Remote,
  /** A tool of this civilization: `{}`. */
  Here,
]);
export type Listing = z.infer<typeof Listing>;

/** Where on another civilization the tool is; `null` for a tool of this civilization. */
export function remote(listing: Listing): Remote | null {
  return "civilization" in listing ? (listing as Remote) : null;
}
