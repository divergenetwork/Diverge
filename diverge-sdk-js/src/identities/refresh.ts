// Spending the refresh token for new tokens.

import { IdentityError } from "./error.js";
import type { Key } from "./key.js";
import { Tokens, post } from "./oauth.js";
import { type Record, recordName, take } from "./record.js";

/**
 * Refresh `record` at its token endpoint, OAuth 2.0 §6, as its public
 * client: its refresh token, its client id, and its `resource` where it
 * has one, with a proof that the sender holds `key`. The answer's
 * tokens are taken into `record`; the caller writes it. A refusal as
 * `invalid_grant` is `signed_out`, any other `refused`.
 */
export async function refresh(record: Record, key: Key): Promise<void> {
  const form: Array<readonly [string, string]> = [
    ["grant_type", "refresh_token"],
    ["refresh_token", record.refresh_token],
    ["client_id", record.client_id],
  ];
  if (record.resource !== null && record.resource !== undefined) {
    form.push(["resource", record.resource]);
  }
  const answer = await post(record.token_endpoint, form, key, Tokens);
  if ("answered" in answer) {
    take(record, answer.answered);
    return;
  }
  if (answer.refused.error === "invalid_grant") {
    throw new IdentityError({ kind: "signed_out", name: recordName(record) });
  }
  throw new IdentityError({ kind: "refused", code: answer.refused.error, description: answer.refused.error_description ?? null });
}
