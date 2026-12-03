// Which account.

import { z } from "zod";

/** An account: one user of one issuer, written `<issuer>.<id>`. */
export const Account = z.object({
  /** The issuer's name. */
  issuer: z.string(),
  /** The user's id at the issuer: the one it never changes, as text. */
  id: z.string(),
});
export type Account = z.infer<typeof Account>;

/** `account` as the Rust's `Display` writes it, and as its files are named: `<issuer>.<id>`. */
export function accountText(account: Account): string {
  return `${account.issuer}.${account.id}`;
}

/** Whether `id` may be an account's: from one to 255 ASCII letters, digits, `-` and `_`. */
export function usable(id: string): boolean {
  return /^[A-Za-z0-9_-]{1,255}$/.test(id);
}
