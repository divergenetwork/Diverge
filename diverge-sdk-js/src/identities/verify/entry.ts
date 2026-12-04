// One issuer's key set, held.

import { type KeySet, find } from "./set.js";

/** The least time between two fetches of one issuer's keys for a `kid` they lack, in milliseconds — rule 5. */
export const REFETCH = 60_000;

/** An issuer's key set, when it was fetched, and when it stops being fresh, both on `performance.now()`'s clock. */
export interface Entry {
  /** The keys, shared with every verification using them. */
  readonly keys: KeySet;
  /** When they were fetched. */
  readonly fetched: number;
  /** When they stop being fresh. */
  readonly expires: number;
}

/** Whether `entry` answers for `kid` at `now`: fresh and holding it, or fresh, lacking it, and fetched too lately to be fetched again for it. */
export function settles(entry: Entry, kid: string, now: number): boolean {
  return now < entry.expires && (find(entry.keys, kid) !== undefined || now - entry.fetched < REFETCH);
}
