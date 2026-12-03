// Asking an issuer for a device code, and waiting on it.

import { z } from "zod";
import { Answered } from "./answered.js";
import { post } from "./device.js";
import { AccountError } from "./error.js";
import type { Issuer } from "./issuer.js";
import type { Tokens } from "./tokens.js";
import { who } from "./who.js";

/** The interval RFC 8628 §3.2 has a client poll at when the issuer names none. */
const INTERVAL = 5;

/** The seconds a `slow_down` adds to the interval, as RFC 8628 §3.5 requires. */
const SLOWER = 5;

/** The grant a device code is spent by, RFC 8628 §3.4. */
const GRANT = "urn:ietf:params:oauth:grant-type:device_code";

/** The device authorization endpoint's answer, RFC 8628 §3.2 — and Google's, which names the page `verification_url`. */
const DeviceCode = z
  .object({
    device_code: z.string(),
    user_code: z.string(),
    verification_uri: z.string().optional(),
    verification_url: z.string().optional(),
    verification_uri_complete: z.string().nullish(),
    expires_in: z.number().int().nonnegative(),
    interval: z.number().int().nonnegative().nullish(),
  })
  .refine((code) => code.verification_uri !== undefined || code.verification_url !== undefined, "a device code names its `verification_uri`");

/** Now, in seconds since the Unix epoch. */
export function now(): number {
  return Math.floor(Date.now() / 1000);
}

/**
 * A login begun at an issuer: what to show the person, and the device
 * code the wait polls with, which is never shown. It is tied to no
 * store: `wait` answers whose account the login is and its tokens, for
 * whoever began it to keep.
 */
export class Device {
  /** The code the person enters. */
  readonly user_code: string;
  /** Where the person enters it: the issuer's own page. */
  readonly verification_uri: string;
  /** Where the person need not enter it, where the issuer gives one. */
  readonly verification_uri_complete: string | null;
  /** The seconds the code is good for. */
  readonly expires_in: number;
  readonly #issuer: Issuer;
  readonly #deviceCode: string;
  readonly #interval: number;
  readonly #expires: number;

  /** Made by `begin`. */
  constructor(parts: { user_code: string; verification_uri: string; verification_uri_complete: string | null; expires_in: number; issuer: Issuer; deviceCode: string; interval: number; expires: number }) {
    this.user_code = parts.user_code;
    this.verification_uri = parts.verification_uri;
    this.verification_uri_complete = parts.verification_uri_complete;
    this.expires_in = parts.expires_in;
    this.#issuer = parts.issuer;
    this.#deviceCode = parts.deviceCode;
    this.#interval = parts.interval;
    this.#expires = parts.expires;
  }

  /** The issuer the login is at. */
  issuer(): Issuer {
    return this.#issuer;
  }

  /**
   * Poll the token endpoint until the person decides, as RFC 8628 §3.5
   * states. An approval has the issuer say who signed in, and the
   * answer is that user's id at the issuer and the tokens the account
   * is. A denial is `denied`, an expired code `expired`, any other
   * refusal `refused`. Nothing is written here.
   */
  async wait(): Promise<{ id: string; tokens: Tokens }> {
    let interval = this.#interval;
    for (;;) {
      await new Promise((resolve) => setTimeout(resolve, interval * 1000));
      if (now() >= this.#expires) {
        throw new AccountError({ kind: "expired" });
      }
      const form: Array<readonly [string, string]> = [
        ["grant_type", GRANT],
        ["device_code", this.#deviceCode],
        ["client_id", this.#issuer.client_id],
      ];
      if (this.#issuer.client_secret !== null) {
        form.push(["client_secret", this.#issuer.client_secret]);
      }
      const answer = await post(this.#issuer.token_endpoint, form, Answered);
      if ("answered" in answer) {
        const answered = answer.answered;
        const id = await who(this.#issuer.who, answered);
        const tokens: Tokens = {
          access_token: answered.access_token ?? null,
          access_expires: answered.expires_in === null || answered.expires_in === undefined ? null : now() + answered.expires_in,
          refresh_token: answered.refresh_token ?? null,
          id_token: answered.id_token ?? null,
        };
        return { id, tokens };
      }
      const { code, description } = answer.refused;
      switch (code) {
        case "authorization_pending":
          break;
        case "slow_down":
          interval += SLOWER;
          break;
        case "expired_token":
          throw new AccountError({ kind: "expired" });
        case "access_denied":
          throw new AccountError({ kind: "denied" });
        default:
          throw new AccountError({ kind: "refused", code, description });
      }
    }
  }
}

/**
 * Begin signing in at `issuer`: a device code asked for, as the client
 * `identity.diverge.network` is there, with the issuer's scope.
 * `Device.wait` ends the login.
 */
export async function begin(issuer: Issuer): Promise<Device> {
  const form: Array<readonly [string, string]> = [
    ["client_id", issuer.client_id],
    ["scope", issuer.scope],
  ];
  const answer = await post(issuer.device_endpoint, form, DeviceCode);
  if ("refused" in answer) {
    throw new AccountError({ kind: "refused", code: answer.refused.code, description: answer.refused.description });
  }
  const code = answer.answered;
  return new Device({
    user_code: code.user_code,
    verification_uri: (code.verification_uri ?? code.verification_url) as string,
    verification_uri_complete: code.verification_uri_complete ?? null,
    expires_in: code.expires_in,
    issuer,
    deviceCode: code.device_code,
    interval: code.interval ?? INTERVAL,
    expires: now() + code.expires_in,
  });
}
