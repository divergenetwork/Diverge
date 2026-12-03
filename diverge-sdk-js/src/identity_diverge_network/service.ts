// `identity.diverge.network`, asked as an account.

import { z } from "zod";
import { AccountError } from "./error.js";
import { ask, success, text } from "./http.js";
import type { Issuer } from "./issuer.js";

/** The header that names the issuer the account's token is from. */
export const ISSUER_HEADER = "diverge-issuer";

/** One subject of an account's. */
export const Subject = z.object({
  /** The subject, whole: `<username>.<name>`, the `sub` of its tokens. */
  subject: z.string(),
  /** Its name: the second part. */
  name: z.string(),
  /** How many refresh tokens it has that have not been ended. */
  refresh_tokens: z.number().int().nonnegative(),
});
export type Subject = z.infer<typeof Subject>;

/** One of a subject's refresh tokens, described — and never the token. */
export const RefreshToken = z.object({
  /** The refresh token's id: no token, and what it is ended by. */
  id: z.string(),
  /** When the login that made it was approved, in seconds since the Unix epoch. */
  created: z.number().int(),
  /** The address the device asked for its code from. */
  ip: z.string(),
  /** The `User-Agent` the device asked with, where it sent one. */
  user_agent: z.string().nullish(),
  /** When it was last spent; absent while it never was. */
  last_used: z.number().int().nullish(),
  /** The address it was last spent from. */
  last_ip: z.string().nullish(),
});
export type RefreshToken = z.infer<typeof RefreshToken>;

/** `GET /subjects`' answer. */
export const Subjects = z.object({ subjects: z.array(Subject) });

/** `GET /subjects/{name}/refresh-tokens`' answer. */
export const RefreshTokens = z.object({ refresh_tokens: z.array(RefreshToken) });

/** `POST /device/{user_code}/approve`'s answer. */
const Approved = z.object({ subject: z.string() });

/** `GET /username`'s and `PUT /username`'s answer. */
const Username = z.object({ username: z.string() });

/** The bytes of a path segment the Rust's `url` escapes in a special URL's path: controls, space, `"`, `#`, `<`, `>`, `?`, `` ` ``, `{`, `}`, `%`, `/`, `\`, and every byte past ASCII. */
function escapedInSegment(byte: number): boolean {
  return byte < 0x20 || byte >= 0x7f || ' "#<>?`{}%/\\'.includes(String.fromCharCode(byte));
}

/** `segment` as one part of a path, as the Rust's `path_segments_mut().extend` writes it. */
function segmentOf(segment: string): string {
  let out = "";
  for (const byte of new TextEncoder().encode(segment)) {
    out += escapedInSegment(byte) ? `%${byte.toString(16).toUpperCase().padStart(2, "0")}` : String.fromCharCode(byte);
  }
  return out;
}

/** `service` with `segments` appended to its path, each one part; `address` where it is no URL a request can be made to. */
export function urlOf(service: string, segments: readonly string[]): URL {
  let url: URL;
  try {
    url = new URL(service);
  } catch {
    throw new AccountError({ kind: "address", address: service });
  }
  if (!url.pathname.startsWith("/")) {
    throw new AccountError({ kind: "address", address: service });
  }
  const base = url.pathname.endsWith("/") ? url.pathname.slice(0, -1) : url.pathname;
  const added = segments.filter((segment) => segment !== "." && segment !== "..").map(segmentOf);
  url.pathname = [base, ...added].join("/");
  return url;
}

/** The body of a success, read as `schema`; one that is not is `answer`. */
function read<T>(schema: z.ZodType<T>, asked: { url: string; status: number; body: string }): T {
  let value: unknown;
  try {
    value = JSON.parse(asked.body) as unknown;
  } catch {
    throw new AccountError({ kind: "answer", ...asked });
  }
  const parsed = schema.safeParse(value);
  if (!parsed.success) {
    throw new AccountError({ kind: "answer", ...asked });
  }
  return parsed.data;
}

/**
 * One request of `identity.diverge.network`, at `service`, as the
 * account `token` is, with `json` as its body where there is one: the
 * URL asked, the status, and the body of a success. The rules:
 *
 * 1. **The path** is `segments`, each one part, escaped as a part.
 * 2. **As the account.** `Authorization: Bearer` carries `token`, and
 *    `ISSUER_HEADER` names the issuer it is from.
 * 3. **A refusal** is any status that is no success, read as
 *    `{"error","error_description"}`: `service`. A body that is not
 *    that is `answer`.
 * 4. **Nowhere else.** No redirect is followed.
 */
export async function request(service: string, issuer: Issuer, token: string, method: string, segments: readonly string[], json: unknown): Promise<{ url: string; status: number; body: string }> {
  // Rule 1.
  const url = urlOf(service, segments);
  // Rule 2.
  const headers: Record<string, string> = { authorization: `Bearer ${token}`, [ISSUER_HEADER]: issuer.name, accept: "application/json" };
  const init: RequestInit & { headers: Record<string, string> } = { method, headers };
  if (json !== undefined) {
    headers["content-type"] = "application/json";
    init.body = JSON.stringify(json);
  }
  const response = await ask(url, init);
  const status = response.status;
  const body = await text(response);
  if (success(status)) {
    return { url: url.toString(), status, body };
  }
  // Rule 3.
  let refusal: unknown = null;
  try {
    refusal = JSON.parse(body) as unknown;
  } catch {
    // Not a refusal.
  }
  const { error, error_description } = (typeof refusal === "object" && refusal !== null ? refusal : {}) as { error?: unknown; error_description?: unknown };
  if (typeof error === "string") {
    throw new AccountError({ kind: "service", status, code: error, description: typeof error_description === "string" ? error_description : null });
  }
  throw new AccountError({ kind: "answer", url: url.toString(), status, body });
}

/**
 * Approve the device's login whose user code is `userCode`, as the
 * subject named `name` of the account `token` is — a token of
 * `issuer`'s, the one `identity.diverge.network` takes — at `service`:
 * `POST /device/{user_code}/approve`. The answer is the subject the
 * device is signed in as, whole. This is for a code the caller began
 * itself, a moment before, and for no other.
 */
export async function approve(service: string, issuer: Issuer, token: string, userCode: string, name: string): Promise<string> {
  return read(Approved, await request(service, issuer, token, "POST", ["device", userCode, "approve"], { name })).subject;
}

/** The username of the account `token` is, at `service`: `GET /username`. `null` where the account has set none. */
export async function username(service: string, issuer: Issuer, token: string): Promise<string | null> {
  try {
    return read(Username, await request(service, issuer, token, "GET", ["username"], undefined)).username;
  } catch (error) {
    if (error instanceof AccountError && error.detail.kind === "service" && error.detail.status === 404) {
      return null;
    }
    throw error;
  }
}

/** Set the username of the account `token` is, at `service`: `PUT /username`, once. The answer is the username, as it was set. */
export async function setUsername(service: string, issuer: Issuer, token: string, name: string): Promise<string> {
  return read(Username, await request(service, issuer, token, "PUT", ["username"], { username: name })).username;
}

/** Whether `name` is some account's username, at `service`: `GET /usernames/{username}`, which anyone may ask, so no token is sent. */
export async function usernameTaken(service: string, name: string): Promise<boolean> {
  const url = urlOf(service, ["usernames", name]);
  const response = await ask(url, { headers: { accept: "application/json" } });
  switch (response.status) {
    case 204:
      return true;
    case 404:
      return false;
    default:
      throw new AccountError({ kind: "answer", url: url.toString(), status: response.status, body: await text(response) });
  }
}

/** A body of `identity.diverge.network`'s, read as `schema`. */
export function readAnswer<T>(schema: z.ZodType<T>, asked: { url: string; status: number; body: string }): T {
  return read(schema, asked);
}
