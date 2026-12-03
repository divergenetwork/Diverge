// A request to an issuer's device or token endpoint, and its answer.

import type { z } from "zod";
import { AccountError } from "./error.js";
import { ask, success, text } from "./http.js";

/** What an endpoint answered: `T`, or a refusal. */
export type Answer<T> = { readonly answered: T } | { readonly refused: { readonly code: string; readonly description: string | null } };

/**
 * POST `form` to `url`, form-encoded, asking for JSON, and read the
 * answer. The rules:
 *
 * 1. **JSON is asked for.** GitHub answers a form unless it is.
 * 2. **A refusal is a body with an `error`**, whatever the status.
 * 3. Any other body with a success status is `T`; one that is not, and
 *    any other body with another status, is `answer`.
 */
export async function post<T>(url: string, form: ReadonlyArray<readonly [string, string]>, schema: z.ZodType<T>): Promise<Answer<T>> {
  const response = await ask(url, {
    method: "POST",
    headers: { accept: "application/json", "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams(form.map(([name, value]) => [name, value])).toString(),
  });
  const status = response.status;
  const body = await text(response);
  const unread = () => new AccountError({ kind: "answer", url, status, body });
  let value: unknown;
  try {
    value = JSON.parse(body) as unknown;
  } catch {
    throw unread();
  }
  // Rule 2.
  if (typeof value === "object" && value !== null) {
    const { error, error_description } = value as { error?: unknown; error_description?: unknown };
    if (typeof error === "string") {
      return { refused: { code: error, description: typeof error_description === "string" ? error_description : null } };
    }
  }
  // Rule 3.
  if (!success(status)) {
    throw unread();
  }
  const parsed = schema.safeParse(value);
  if (!parsed.success) {
    throw unread();
  }
  return { answered: parsed.data };
}
