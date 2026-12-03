// Who a login signed in, and what an ID token says.

import { decodeBase64url } from "../identities/base64url.js";
import { usable } from "./account.js";
import { AccountError } from "./error.js";
import { ask, success } from "./http.js";
import type { Who } from "./issuer.js";
import type { Answered } from "./answered.js";

/** The claims of `jwt`, its payload read and nothing checked; `null` when it is no JWT. */
export function claims(jwt: string): { readonly [claim: string]: unknown } | null {
  const payload = jwt.split(".")[1];
  if (payload === undefined) {
    return null;
  }
  const bytes = decodeBase64url(payload, false);
  if (bytes === null) {
    return null;
  }
  try {
    const value = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)) as unknown;
    return typeof value === "object" && value !== null && !Array.isArray(value) ? (value as { [claim: string]: unknown }) : null;
  } catch {
    return null;
  }
}

/**
 * The id of the user `tokens` are for, as `who` learns it:
 *
 * 1. `asked`: the URL is asked with the access token as its bearer, and
 *    the answer's `id` — a number, written as its digits, or text — is
 *    the user's. No access token, an answer that is not a success, and
 *    one with no `id` are `id`.
 * 2. `id_token`: the ID token's `sub`. None is `id`.
 * 3. An id that cannot name a file is `id`.
 */
export async function who(how: Who, tokens: Answered): Promise<string> {
  let id: string;
  if (how.kind === "asked") {
    const token = tokens.access_token;
    if (token === null || token === undefined) {
      throw new AccountError({ kind: "id" });
    }
    const response = await ask(how.url, { headers: { authorization: `Bearer ${token}`, accept: "application/json" } });
    if (!success(response.status)) {
      throw new AccountError({ kind: "id" });
    }
    let answer: unknown;
    try {
      answer = await response.json();
    } catch (error) {
      throw new AccountError({ kind: "http" }, error);
    }
    const named = typeof answer === "object" && answer !== null ? (answer as { id?: unknown }).id : undefined;
    if (typeof named === "number") {
      id = String(named);
    } else if (typeof named === "string") {
      id = named;
    } else {
      throw new AccountError({ kind: "id" });
    }
  } else {
    const sub = typeof tokens.id_token === "string" ? claims(tokens.id_token)?.["sub"] : undefined;
    if (typeof sub !== "string") {
      throw new AccountError({ kind: "id" });
    }
    id = sub;
  }
  if (!usable(id)) {
    throw new AccountError({ kind: "id" });
  }
  return id;
}
