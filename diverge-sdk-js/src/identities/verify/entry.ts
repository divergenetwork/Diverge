// One issuer's key set, held.

/** The least time between two fetches of one issuer's keys for a `kid` they lack, in milliseconds — rule 5. */
export const REFETCH = 60_000;

/** One JSON Web Key of a set, as the issuer wrote it. */
export type Jwk = { readonly kid?: unknown } & { readonly [member: string]: unknown };

/** An issuer's key set, when it was fetched, and when it stops being fresh, both on `performance.now()`'s clock. */
export interface Entry {
  readonly keys: readonly Jwk[];
  readonly fetched: number;
  readonly expires: number;
}

/** The key of `entry` whose `kid` is `kid`. */
export function find(keys: readonly Jwk[], kid: string): Jwk | undefined {
  return keys.find((key) => key.kid === kid);
}

/** Whether `entry` answers for `kid` at `now`: fresh and holding it, or fresh, lacking it, and fetched too lately to be fetched again for it. */
export function settles(entry: Entry, kid: string, now: number): boolean {
  return now < entry.expires && (find(entry.keys, kid) !== undefined || now - entry.fetched < REFETCH);
}
