// The identity's file.

import { readFile } from "node:fs/promises";
import { z } from "zod";
import { claims, now, sameBytes, thumbprintOf } from "./claims.js";
import { IdentityError } from "./error.js";
import { writeWhole } from "./key.js";
import type { Name, Paths } from "./name.js";
import type { Tokens } from "./oauth.js";
import { Token } from "./token.js";

/**
 * Everything an identity's file holds: who it is, how it refreshes,
 * and the tokens it holds now — the Rust's `Record`, member for member
 * and in its order, an absent value written `null`. No type outside
 * this module has it.
 */
export const Record = z.object({
  /** The issuer identifier. */
  issuer: z.string(),
  /** The subject. */
  subject: z.string(),
  /** The client the identity signed in through. */
  client_id: z.string(),
  /** The issuer's token endpoint, from its discovery document at the login. */
  token_endpoint: z.string(),
  /** The scope granted. */
  scope: z.string(),
  /** The audience asked for at the login, asked again at every refresh. */
  resource: z.string().nullish(),
  /** The refresh token: the newest the issuer answered. */
  refresh_token: z.string(),
  /** The access token. */
  access_token: z.string(),
  /** When the access token expires, in seconds since the Unix epoch. */
  access_expires: z.number().int(),
  /** The ID token, where the issuer answered one. */
  id_token: z.string().nullish(),
  /** When the ID token expires. */
  id_expires: z.number().int().nullish(),
});
export type Record = z.infer<typeof Record>;

/** The identity `record` is. */
export function recordName(record: Record): Name {
  return { issuer: record.issuer, subject: record.subject };
}

/** The access token, as handed out. */
export function access(record: Record): Token {
  return new Token(record.access_token, record.access_expires);
}

/** The ID token, as handed out, where there is one. */
export function id(record: Record): Token | null {
  if (record.id_token === null || record.id_token === undefined || record.id_expires === null || record.id_expires === undefined) {
    return null;
  }
  return new Token(record.id_token, record.id_expires);
}

/**
 * Whether the access token held is bound to the key whose thumbprint
 * is `thumbprint`, by its `cnf.jkt`; `false` where the access token is
 * no JWT, or is bound to another key or to none.
 */
export function bound(record: Record, thumbprint: Uint8Array): boolean {
  const named = thumbprintOf(claims(record.access_token)?.cnf);
  return named !== null && sameBytes(named, thumbprint);
}

/**
 * The record `answer` makes for a new sign-in. The subject is the ID
 * token's `sub` (`subject` where there is none); an answer with no
 * refresh token is `no_refresh_token`, and one whose ID token has no
 * `exp` is `no_expiry`.
 */
export function signedIn(issuer: string, clientId: string, tokenEndpoint: string, scope: string, resource: string | null, answer: Tokens): Record {
  const subject = typeof answer.id_token === "string" ? claims(answer.id_token)?.sub : null;
  if (subject === null || subject === undefined) {
    throw new IdentityError({ kind: "subject" });
  }
  if (answer.refresh_token === null || answer.refresh_token === undefined) {
    throw new IdentityError({ kind: "no_refresh_token" });
  }
  const record: Record = {
    issuer,
    subject,
    client_id: clientId,
    token_endpoint: tokenEndpoint,
    scope,
    resource,
    refresh_token: answer.refresh_token,
    access_token: "",
    access_expires: 0,
    id_token: null,
    id_expires: null,
  };
  take(record, answer);
  if (record.id_expires === null || record.id_expires === undefined) {
    throw new IdentityError({ kind: "no_expiry" });
  }
  return record;
}

/**
 * The tokens of `answer` taken into `record`: the access token, and its
 * expiry from `expires_in`, else from its own `exp`, else `no_expiry`;
 * the refresh token where the answer rotated it; the scope where the
 * answer has one; and the ID token where the answer has one — and,
 * where it has none, the ID token held let go.
 */
export function take(record: Record, answer: Tokens): void {
  let expires: number;
  if (answer.expires_in !== null && answer.expires_in !== undefined) {
    expires = now() + answer.expires_in;
  } else {
    const exp = claims(answer.access_token)?.exp;
    if (exp === null || exp === undefined) {
      throw new IdentityError({ kind: "no_expiry" });
    }
    expires = exp;
  }
  record.access_token = answer.access_token;
  record.access_expires = expires;
  if (answer.refresh_token !== null && answer.refresh_token !== undefined) {
    record.refresh_token = answer.refresh_token;
  }
  if (answer.id_token !== null && answer.id_token !== undefined) {
    record.id_expires = claims(answer.id_token)?.exp ?? null;
    record.id_token = answer.id_token;
  } else {
    record.id_token = null;
    record.id_expires = null;
  }
  if (answer.scope !== null && answer.scope !== undefined) {
    record.scope = answer.scope;
  }
}

/** The record at `paths`, or `null` when there is no such file. The caller holds the lock. */
export async function readRecord(paths: Paths): Promise<Record | null> {
  let text: string;
  try {
    text = await readFile(paths.record, "utf8");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return null;
    }
    throw new IdentityError({ kind: "io", path: paths.record }, error);
  }
  let value: unknown;
  try {
    value = JSON.parse(text) as unknown;
  } catch (error) {
    throw new IdentityError({ kind: "json", path: paths.record }, error);
  }
  const parsed = Record.safeParse(value);
  if (!parsed.success) {
    throw new IdentityError({ kind: "json", path: paths.record }, parsed.error);
  }
  return parsed.data;
}

/**
 * Write `record` at `paths`: whole, to the staging file — made
 * owner-only — and renamed over the record, as the Rust writes it:
 * pretty-printed, its members in its order, an absent value `null`.
 * The caller holds the lock, and the folder exists.
 */
export async function writeRecord(paths: Paths, record: Record): Promise<void> {
  const ordered = {
    issuer: record.issuer,
    subject: record.subject,
    client_id: record.client_id,
    token_endpoint: record.token_endpoint,
    scope: record.scope,
    resource: record.resource ?? null,
    refresh_token: record.refresh_token,
    access_token: record.access_token,
    access_expires: record.access_expires,
    id_token: record.id_token ?? null,
    id_expires: record.id_expires ?? null,
  };
  await writeWhole(paths.staging, paths.record, JSON.stringify(ordered, null, 2));
}
