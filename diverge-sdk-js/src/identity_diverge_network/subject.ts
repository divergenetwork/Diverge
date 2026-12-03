// A subject of `identity.diverge.network`, read.

import { AccountError } from "./error.js";

/**
 * The username of the account that owns `subject` at
 * `identity.diverge.network`, and the subject's name:
 * `<username>.<name>`, split at the first period, neither empty; else
 * `subject`.
 */
export function parts(subject: string): { username: string; name: string } {
  const at = subject.indexOf(".");
  if (at > 0 && at < subject.length - 1) {
    return { username: subject.slice(0, at), name: subject.slice(at + 1) };
  }
  throw new AccountError({ kind: "subject", subject });
}
