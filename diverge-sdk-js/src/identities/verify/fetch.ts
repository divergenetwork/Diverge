// Fetching an issuer's key set.

import { at, discover } from "../discovery.js";
import type { Entry, Jwk } from "./entry.js";
import { VerifyError } from "./error.js";

/** The shortest a `max-age` holds a key set for, in seconds. */
const SHORTEST = 60;

/** The longest a `max-age` holds a key set for, in seconds. */
const LONGEST = 24 * 60 * 60;

/** `issuer`'s key set, fetched now — rule 6 — and when it stops being fresh, rule 4; `lifetime` seconds where no `max-age` is named. */
export async function fetchEntry(issuer: string, lifetime: number): Promise<Entry> {
  const failed = (why: string) => new VerifyError({ kind: "fetch", why });
  let jwksUri: string | null | undefined;
  try {
    jwksUri = (await discover(issuer)).jwks_uri;
  } catch (error) {
    throw failed(error instanceof Error ? error.message : String(error));
  }
  if (jwksUri === null || jwksUri === undefined) {
    throw failed(`the document at \`${at(issuer)}\` names no jwks_uri`);
  }
  let body: unknown;
  let seconds: number;
  try {
    const response = await fetch(jwksUri, { redirect: "manual" });
    if (response.status >= 400) {
      throw new Error(`HTTP status ${response.status} for \`${jwksUri}\``);
    }
    const age = maxAge(response.headers.get("cache-control"));
    seconds = age === null ? lifetime : Math.min(Math.max(age, SHORTEST), LONGEST);
    body = await response.json();
  } catch (error) {
    throw failed(error instanceof Error ? error.message : String(error));
  }
  const keys = typeof body === "object" && body !== null ? (body as { keys?: unknown }).keys : undefined;
  if (!Array.isArray(keys) || !keys.every((key) => typeof key === "object" && key !== null)) {
    throw failed(`the key set at \`${jwksUri}\` is no JSON Web Key Set`);
  }
  const fetched = performance.now();
  return { keys: keys as Jwk[], fetched, expires: fetched + seconds * 1000 };
}

/** The `max-age` a `Cache-Control` value names, in seconds, where it names one. */
function maxAge(cacheControl: string | null): number | null {
  if (cacheControl === null) {
    return null;
  }
  for (const directive of cacheControl.split(",")) {
    const trimmed = directive.trim();
    if (trimmed.startsWith("max-age=")) {
      const value = trimmed.slice("max-age=".length).replace(/^"+|"+$/g, "");
      if (/^\d+$/.test(value)) {
        return Number(value);
      }
    }
  }
  return null;
}
