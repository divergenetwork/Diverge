// The issuers.

import { AccountError } from "./error.js";

/** How the user a login signed in is learned: asked of a URL, whose JSON answer's `id` is the user's, or read from the ID token's `sub`. */
export type Who = { readonly kind: "asked"; readonly url: string } | { readonly kind: "id_token" };

/** Which of an account's tokens: the access token, or the ID token. */
export type Which = "access" | "id";

/**
 * An issuer of accounts' own sign-ins — GitHub, Google — as
 * `identity.diverge.network` is a client of it: everything this module
 * needs of it, and nothing else.
 */
export interface Issuer {
  /** The issuer's name: the word it is asked for by, and the first part of every account of its. */
  readonly name: string;
  /** The client `identity.diverge.network` is at the issuer. */
  readonly client_id: string;
  /** That client's secret, where the issuer asks for one to spend a device code — one the issuer itself does not hold to be a secret. */
  readonly client_secret: string | null;
  /** Where a device code is asked for, RFC 8628 §3.1. */
  readonly device_endpoint: string;
  /** Where it is spent, RFC 8628 §3.4, and a refresh token after it. */
  readonly token_endpoint: string;
  /** The scope asked for. */
  readonly scope: string;
  /** How the user is learned. */
  readonly who: Who;
  /** Where the user's own details are read, with the access token as bearer. */
  readonly info_endpoint: string;
  /** Which of the account's tokens `identity.diverge.network` takes as the account. */
  readonly presents: Which;
}

/** Every issuer there is, as the Rust lists them. One more is one more entry here. */
export const ISSUERS: readonly Issuer[] = [
  // GitHub: an OAuth app, the device flow switched on. No scope. Its
  // token names nobody, so GitHub is asked who the user is.
  {
    name: "github",
    client_id: "Ov23lij4pJSNsCRscWua",
    client_secret: null,
    device_endpoint: "https://github.com/login/device/code",
    token_endpoint: "https://github.com/login/oauth/access_token",
    scope: "",
    who: { kind: "asked", url: "https://api.github.com/user" },
    info_endpoint: "https://api.github.com/user",
    presents: "access",
  },
  // Google: a client for TVs and limited-input devices, whose secret
  // Google does not hold to be one. `openid` has the token endpoint
  // answer an ID token, which is what is presented.
  {
    name: "google",
    client_id: "562291546590-t128jl54jlfqo70kj9otoqspnnsjqo69.apps.googleusercontent.com",
    client_secret: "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",
    device_endpoint: "https://oauth2.googleapis.com/device/code",
    token_endpoint: "https://oauth2.googleapis.com/token",
    scope: "openid email profile",
    who: { kind: "id_token" },
    info_endpoint: "https://openidconnect.googleapis.com/v1/userinfo",
    presents: "id",
  },
];

/** The issuer named `name`, exactly, or `issuer` with the names there are. */
export function issuer(name: string): Issuer {
  const found = ISSUERS.find((each) => each.name === name);
  if (found === undefined) {
    throw new AccountError({ kind: "issuer", named: name, known: ISSUERS.map((each) => each.name) });
  }
  return found;
}
