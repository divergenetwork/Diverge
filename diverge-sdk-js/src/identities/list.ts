// Every identity.

import { readdir } from "node:fs/promises";
import { join } from "node:path";
import { decode } from "./encode.js";
import { IdentityError } from "./error.js";
import type { Identities } from "./identities.js";
import { type Name, compareNames } from "./name.js";

/**
 * Every identity, by issuer and then subject, as the folders and the
 * files are named: a folder or a `.json` file whose name the encoding
 * did not make is passed over, and so are the locks and the staging
 * files. No token is read.
 */
export async function list(identities: Identities): Promise<Name[]> {
  const names: Name[] = [];
  for (const issuer of await entries(identities.folder)) {
    for (const file of await entries(join(identities.folder, issuer))) {
      if (!file.endsWith(".json")) {
        continue;
      }
      const stem = file.slice(0, -".json".length);
      if (stem.startsWith(".")) {
        continue;
      }
      const decodedIssuer = decode(issuer);
      const decodedSubject = decode(stem);
      if (decodedIssuer !== null && decodedSubject !== null) {
        names.push({ issuer: decodedIssuer, subject: decodedSubject });
      }
    }
  }
  return names.sort(compareNames);
}

/** Every entry of `folder`, by name; none where the folder is absent. */
async function entries(folder: string): Promise<string[]> {
  try {
    return await readdir(folder);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return [];
    }
    throw new IdentityError({ kind: "io", path: folder }, error);
  }
}
