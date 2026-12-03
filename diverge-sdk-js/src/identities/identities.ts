// The identities at a root.

import { mkdir } from "node:fs/promises";
import { join } from "node:path";
import { IdentityError } from "./error.js";
import { accessToken, idToken, presentation } from "./fresh.js";
import type { Key } from "./key.js";
import { list } from "./list.js";
import { login, tryLogin } from "./login/device.js";
import type { Pending } from "./login/pending.js";
import { type Name, type Paths, paths } from "./name.js";
import { remove } from "./remove.js";
import type { Token } from "./token.js";

/** The folder under the root the identities are kept in. */
export const FOLDER = "identities";

/**
 * The identities at a root, open: the folder. Every request to an
 * issuer is made with `fetch`, following no redirect, so no issuer's
 * answer can send a request elsewhere.
 */
export class Identities {
  /** `<root>/identities`. */
  readonly folder: string;

  private constructor(folder: string) {
    this.folder = folder;
  }

  /** The identities under `<root>/identities/`, the folder made owner-only where it is absent. */
  static async open(root: string): Promise<Identities> {
    const folder = join(root, FOLDER);
    await folderOwned(folder);
    return new Identities(folder);
  }

  /** The files of `name`. */
  paths(name: Name): Paths {
    return paths(this.folder, name);
  }

  /** `name`'s access token, good for longer than `validFor` seconds from now, and bound to the identity's key on this host: the one presented — rule 4. */
  accessToken(name: Name, validFor: number): Promise<Token> {
    return accessToken(this, name, validFor);
  }

  /** `name`'s ID token, good for longer than `validFor` seconds from now; `no_id_token` where its issuer answered none. It is presented to nobody. */
  idToken(name: Name, validFor: number): Promise<Token> {
    return idToken(this, name, validFor);
  }

  /** What `name` presents in a handshake: its access token, good for longer than `validFor` seconds, and the key it is bound to, read together under the identity's lock. */
  presentation(name: Name, validFor: number): Promise<{ token: Token; key: Key }> {
    return presentation(this, name, validFor);
  }

  /** Every identity, by issuer and then subject, as the folders and files are named. No token is read. */
  list(): Promise<Name[]> {
    return list(this);
  }

  /** Remove `name`'s file, and its key with it, under its lock; whether there was a file. */
  remove(name: Name): Promise<boolean> {
    return remove(this, name);
  }

  /** Begin signing `name` in as the public client `clientId` — rule 6 — waiting for the identity's lock while another holds it. */
  login(name: Name, clientId: string, scope: string, resource: string | null): Promise<Pending> {
    return login(this, name, clientId, scope, resource);
  }

  /** `login`, the lock taken only if nobody holds it: `held` at once if another does. */
  tryLogin(name: Name, clientId: string, scope: string, resource: string | null): Promise<Pending> {
    return tryLogin(this, name, clientId, scope, resource);
  }
}

/** Make `folder`, and those above it, where absent: owner-only on Unix. */
export async function folderOwned(folder: string): Promise<void> {
  try {
    await mkdir(folder, { recursive: true, mode: 0o700 });
  } catch (error) {
    throw new IdentityError({ kind: "io", path: folder }, error);
  }
}
