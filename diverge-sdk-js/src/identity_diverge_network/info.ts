// What an issuer says of an account's user.

import { AccountError } from "./error.js";
import { ask, success, text } from "./http.js";
import type { Issuer } from "./issuer.js";

/**
 * What `issuer` says of the user `accessToken` is, now: the JSON its
 * own endpoint answers, as the issuer wrote it. The rules:
 *
 * 1. **The issuer's own shape.** Nothing is renamed.
 * 2. **Asked every time.** Nothing of the answer is kept.
 * 3. **Refused.** `401` or `403` is `refused`, `unauthorized`.
 * 4. **No token** is in the answer.
 */
export async function info(issuer: Issuer, accessToken: string): Promise<unknown> {
  const response = await ask(issuer.info_endpoint, { headers: { authorization: `Bearer ${accessToken}`, accept: "application/json" } });
  const status = response.status;
  // Rule 3.
  if (status === 401 || status === 403) {
    throw new AccountError({ kind: "refused", code: "unauthorized", description: null });
  }
  const body = await text(response);
  const unread = () => new AccountError({ kind: "answer", url: issuer.info_endpoint, status, body });
  if (!success(status)) {
    throw unread();
  }
  // Rule 1.
  try {
    return JSON.parse(body) as unknown;
  } catch {
    throw unread();
  }
}
