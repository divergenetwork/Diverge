// How every request here is made.

import { AccountError } from "./error.js";

/** What every request names itself as: GitHub's API refuses one that names nothing. */
const USER_AGENT = "diverge";

/**
 * `fetch`, as the Rust's client is built: no redirect followed, so no
 * answer can send a request, and the token it carries, elsewhere; and
 * the user agent `diverge`. A failure to ask is `http`.
 */
export async function ask(url: string | URL, init: RequestInit & { headers?: Record<string, string> }): Promise<Response> {
  try {
    return await fetch(url, { ...init, redirect: "manual", headers: { "user-agent": USER_AGENT, ...init.headers } });
  } catch (error) {
    throw new AccountError({ kind: "http" }, error);
  }
}

/** The body of `response`, as text; a failure to read it is `http`. */
export async function text(response: Response): Promise<string> {
  try {
    return await response.text();
  } catch (error) {
    throw new AccountError({ kind: "http" }, error);
  }
}

/** Whether `status` is a success. */
export function success(status: number): boolean {
  return status >= 200 && status < 300;
}
