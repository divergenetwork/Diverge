// A token, good for as long as asked.

import { stat } from "node:fs/promises";
import * as file_lock from "../file_lock/index.js";
import { now } from "./claims.js";
import { IdentityError } from "./error.js";
import type { Identities } from "./identities.js";
import { type Key, ensureKey } from "./key.js";
import type { Name } from "./name.js";
import { type Record, access, bound, id, readRecord, writeRecord } from "./record.js";
import { refresh } from "./refresh.js";
import type { Token } from "./token.js";

/** `name`'s access token, good for longer than `validFor` seconds, bound to the identity's key. */
export async function accessToken(identities: Identities, name: Name, validFor: number): Promise<Token> {
  return (await presentation(identities, name, validFor)).token;
}

/** `name`'s ID token, good for longer than `validFor` seconds; `no_id_token` where it holds none. */
export async function idToken(identities: Identities, name: Name, validFor: number): Promise<Token> {
  return (await fresh(identities, name, validFor, id, false)).token;
}

/**
 * What `name` presents in a handshake: its access token, good for
 * longer than `validFor` seconds from now, and the key that token is
 * bound to — read together, under the identity's lock. The rules:
 *
 * 1. **The key first.** The identity's key is read, and made where it
 *    has none.
 * 2. **A token of another key is no token.** An access token held that
 *    is bound to another key, or to none, is refreshed, whatever its
 *    expiry.
 * 3. **An issuer that binds no key cannot be presented.** A refresh
 *    whose access token is still not bound to the key is `unbound`.
 * 4. **A new key signs in again.** Where the key was made now — there
 *    was none, or one of a former kind, see `Key`, rule 4 — a refresh
 *    the issuer refuses, or whose access token is not bound to the new
 *    key, is `rekeyed`: the refresh token is bound to the key that is
 *    gone.
 */
export async function presentation(identities: Identities, name: Name, validFor: number): Promise<{ token: Token; key: Key }> {
  return fresh(identities, name, validFor, access, true);
}

/**
 * The token `pick` takes from `name`'s record, and the identity's key,
 * the token refreshed first when it is good for no longer than
 * `validFor` seconds — or, where `bind` is set, when the access token
 * held is not bound to the key. The lock is taken before the file is
 * read and let go after it is written, on every path.
 */
async function fresh(identities: Identities, name: Name, validFor: number, pick: (record: Record) => Token | null, bind: boolean): Promise<{ token: Token; key: Key }> {
  const paths = identities.paths(name);
  try {
    await stat(paths.folder);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      throw new IdentityError({ kind: "missing", name });
    }
    throw new IdentityError({ kind: "io", path: paths.folder }, error);
  }
  let held: file_lock.Held;
  try {
    held = await file_lock.waitExclusive(paths.lock);
  } catch (error) {
    throw new IdentityError({ kind: "lock" }, error);
  }
  let record: Record;
  let key: Key;
  let thumbprint: Uint8Array;
  let made: boolean;
  const until = now() + Math.floor(validFor);
  try {
    const read = await readRecord(paths);
    if (read === null) {
      throw new IdentityError({ kind: "missing", name });
    }
    record = read;
    ({ key, made } = await ensureKey(paths));
    thumbprint = await key.thumbprint();
    if (!bind || bound(record, thumbprint)) {
      const token = pick(record);
      if (token !== null && token.expires > until) {
        return { token, key };
      }
    }
    try {
      await refresh(record, key);
    } catch (error) {
      // Rule 4: the refresh token is bound to the key that is gone.
      if (made && error instanceof IdentityError && (error.kind === "signed_out" || error.kind === "refused")) {
        throw new IdentityError({ kind: "rekeyed", name });
      }
      throw error;
    }
    await writeRecord(paths, record);
  } finally {
    await held.release();
  }
  const token = pick(record);
  if (token === null) {
    throw new IdentityError({ kind: "no_id_token" });
  }
  if (bind && !bound(record, thumbprint)) {
    throw new IdentityError(made ? { kind: "rekeyed", name } : { kind: "unbound", name });
  }
  if (token.expires <= until) {
    throw new IdentityError({ kind: "too_short", expires_in: token.expires - now() });
  }
  return { token, key };
}
