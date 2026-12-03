// A login waiting for a person.

import type * as file_lock from "../../file_lock/index.js";
import { now } from "../claims.js";
import { IdentityError } from "../error.js";
import type { Identities } from "../identities.js";
import type { Key } from "../key.js";
import { type Name, sameName } from "../name.js";
import { Tokens, post } from "../oauth.js";
import { recordName, signedIn, writeRecord } from "../record.js";

/** The seconds a `slow_down` adds to the interval, as RFC 8628 §3.5 requires. */
const SLOWER = 5;

/** Everything a `Pending` is made of. */
export interface PendingParts {
  readonly user_code: string;
  readonly verification_uri: string;
  readonly verification_uri_complete: string | null;
  readonly expires_in: number;
  readonly identities: Identities;
  readonly name: Name;
  readonly held: file_lock.Held;
  readonly issuer: string;
  readonly clientId: string;
  readonly tokenEndpoint: string;
  readonly scope: string;
  readonly resource: string | null;
  readonly key: Key;
  readonly deviceCode: string;
  readonly interval: number;
  readonly expires: number;
}

/**
 * A login begun: what to show the person, and the device code the wait
 * polls with, which is never shown. It holds the identity's lock from
 * `login` on, and lets it go at the end of `wait`, however the login
 * ended — or at `release`, for a login abandoned unwaited, where the
 * Rust's would let it go on drop.
 */
export class Pending {
  /** The code the person enters. */
  readonly user_code: string;
  /** Where the person enters it. */
  readonly verification_uri: string;
  /** Where the person need not enter it: the URI with the code in it, where the issuer gives one. */
  readonly verification_uri_complete: string | null;
  /** The seconds the code is good for. */
  readonly expires_in: number;
  readonly #parts: PendingParts;

  /** Made by `Identities.login`. */
  constructor(parts: PendingParts) {
    this.user_code = parts.user_code;
    this.verification_uri = parts.verification_uri;
    this.verification_uri_complete = parts.verification_uri_complete;
    this.expires_in = parts.expires_in;
    this.#parts = parts;
  }

  /**
   * Poll the token endpoint until the person decides, as RFC 8628 §3.5
   * states: every `interval` seconds, five more at each `slow_down`, on
   * through `authorization_pending`. An approval as the identity named
   * writes it — replacing one already there — under the lock the login
   * holds, and answers its name; an approval as another subject is
   * `other_subject`, and nothing is written; a denial is `denied`, an
   * expired code `expired`, any other refusal `refused`. The lock is
   * let go as this returns, on every path.
   */
  async wait(): Promise<Name> {
    const parts = this.#parts;
    try {
      let interval = parts.interval;
      for (;;) {
        await new Promise((resolve) => setTimeout(resolve, interval * 1000));
        if (now() >= parts.expires) {
          throw new IdentityError({ kind: "expired" });
        }
        const form: Array<readonly [string, string]> = [
          ["grant_type", "urn:ietf:params:oauth:grant-type:device_code"],
          ["device_code", parts.deviceCode],
          ["client_id", parts.clientId],
        ];
        const answer = await post(parts.tokenEndpoint, form, parts.key, Tokens);
        if ("answered" in answer) {
          return await this.#keep(answer.answered);
        }
        const { error, error_description } = answer.refused;
        switch (error) {
          case "authorization_pending":
            break;
          case "slow_down":
            interval += SLOWER;
            break;
          case "expired_token":
            throw new IdentityError({ kind: "expired" });
          case "access_denied":
            throw new IdentityError({ kind: "denied" });
          default:
            throw new IdentityError({ kind: "refused", code: error, description: error_description ?? null });
        }
      }
    } finally {
      await parts.held.release();
    }
  }

  /** Abandon the login unwaited: its lock let go. */
  async release(): Promise<void> {
    await this.#parts.held.release();
  }

  /** The identity the approval's tokens are, written under the lock the login holds: refused, and nothing written, when it is not the identity the login named. */
  async #keep(tokens: Tokens): Promise<Name> {
    const parts = this.#parts;
    const record = signedIn(parts.issuer, parts.clientId, parts.tokenEndpoint, parts.scope, parts.resource, tokens);
    const name = recordName(record);
    if (!sameName(name, parts.name)) {
      throw new IdentityError({ kind: "other_subject", expected: parts.name, answered: name });
    }
    await writeRecord(parts.identities.paths(name), record);
    return name;
  }
}
