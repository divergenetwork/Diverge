// An account's file.

import { open, readFile, rename } from "node:fs/promises";
import { join } from "node:path";
import { z } from "zod";
import { type Account, accountText } from "./account.js";
import { AccountError } from "./error.js";
import { Tokens } from "./tokens.js";

/**
 * Everything an account's file holds: who it is, and its tokens beside
 * the two in the file, as the Rust's flattened `Record` writes them. No
 * type outside this module has it.
 */
export const Record = Tokens.extend({
  /** The issuer's name. */
  issuer: z.string(),
  /** The user's id at the issuer. */
  id: z.string(),
});
export type Record = z.infer<typeof Record>;

/** The files of one account. */
export interface Paths {
  /** The account: `<issuer>.<id>.json`. */
  readonly record: string;
  /** Its lock: `<issuer>.<id>.lock`. */
  readonly lock: string;
  /** Where a write is staged before it is renamed over the record: `.<issuer>.<id>.json.writing`. */
  readonly staging: string;
}

/** The files of `account`, under the accounts' folder `folder`. */
export function paths(folder: string, account: Account): Paths {
  const named = accountText(account);
  return { record: join(folder, `${named}.json`), lock: join(folder, `${named}.lock`), staging: join(folder, `.${named}.json.writing`) };
}

/** The record at `paths`, or `null` where there is no such file. The caller holds the lock. */
export async function readRecord(paths: Paths): Promise<Record | null> {
  let text: string;
  try {
    text = await readFile(paths.record, "utf8");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return null;
    }
    throw new AccountError({ kind: "io", path: paths.record }, error);
  }
  let value: unknown;
  try {
    value = JSON.parse(text) as unknown;
  } catch (error) {
    throw new AccountError({ kind: "json" }, error);
  }
  const parsed = Record.safeParse(value);
  if (!parsed.success) {
    throw new AccountError({ kind: "json" }, parsed.error);
  }
  return parsed.data;
}

/**
 * Write `record` at `paths`: whole, to the staging file — made
 * owner-only, synced — and renamed over the record, as the Rust writes
 * it: pretty-printed, `issuer`, `id`, then the tokens in their order,
 * an absent value `null`. The caller holds the lock.
 */
export async function writeRecord(paths: Paths, record: Record): Promise<void> {
  const ordered = {
    issuer: record.issuer,
    id: record.id,
    access_token: record.access_token ?? null,
    access_expires: record.access_expires ?? null,
    refresh_token: record.refresh_token ?? null,
    id_token: record.id_token ?? null,
  };
  try {
    const file = await open(paths.staging, "w", 0o600);
    try {
      await file.writeFile(JSON.stringify(ordered, null, 2));
      await file.sync();
    } finally {
      await file.close();
    }
  } catch (error) {
    throw new AccountError({ kind: "io", path: paths.staging }, error);
  }
  try {
    await rename(paths.staging, paths.record);
  } catch (error) {
    throw new AccountError({ kind: "io", path: paths.record }, error);
  }
}
