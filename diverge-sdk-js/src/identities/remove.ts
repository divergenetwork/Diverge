// Signing an identity out of the host.

import { rm, stat } from "node:fs/promises";
import * as file_lock from "../file_lock/index.js";
import { IdentityError } from "./error.js";
import type { Identities } from "./identities.js";
import type { Name } from "./name.js";

/**
 * Remove `name`'s file, and its key with it, under its lock. The answer
 * is whether there was a file. The lock file stays, as every lock file
 * does, and the issuer is not told.
 */
export async function remove(identities: Identities, name: Name): Promise<boolean> {
  const paths = identities.paths(name);
  try {
    await stat(paths.folder);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return false;
    }
    throw new IdentityError({ kind: "io", path: paths.folder }, error);
  }
  let held: file_lock.Held;
  try {
    held = await file_lock.waitExclusive(paths.lock);
  } catch (error) {
    throw new IdentityError({ kind: "lock" }, error);
  }
  try {
    const removed = await removeFile(paths.record);
    await removeFile(paths.key);
    return removed;
  } finally {
    await held.release();
  }
}

/** Remove the file at `path`; whether there was one. */
async function removeFile(path: string): Promise<boolean> {
  try {
    await rm(path);
    return true;
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return false;
    }
    throw new IdentityError({ kind: "io", path }, error);
  }
}
