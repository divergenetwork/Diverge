// Why an identity could not be read, refreshed or signed in.

import { type Name, nameText } from "./name.js";

/** What went wrong, and what it names: the Rust `identities::Error`'s variants. */
export type IdentityErrorDetail =
  /** A folder or a file could not be made, read or written. */
  | { readonly kind: "io"; readonly path: string }
  /** An identity's lock could not be taken. */
  | { readonly kind: "lock" }
  /** An identity's file is not one this module wrote. */
  | { readonly kind: "json"; readonly path: string }
  /** There is no such identity on this host. */
  | { readonly kind: "missing"; readonly name: Name }
  /** An issuer could not be reached, or its answer read. */
  | { readonly kind: "http" }
  /** An issuer's discovery document is not the issuer's, or lacks what a login needs: why. */
  | { readonly kind: "discovery"; readonly why: string }
  /** The issuer is not an `https` URL, nor an `http` one on a loopback host. */
  | { readonly kind: "issuer"; readonly issuer: string }
  /** An endpoint answered with a body that is neither its answer nor a refusal. */
  | { readonly kind: "answer"; readonly url: string; readonly status: number; readonly body: string }
  /** The issuer refused: its error code, and what it said. */
  | { readonly kind: "refused"; readonly code: string; readonly description: string | null }
  /** The identity's refresh token is no longer good: it signs in again. */
  | { readonly kind: "signed_out"; readonly name: Name }
  /** The sign-in's device code expired before it was decided. */
  | { readonly kind: "expired" }
  /** A login that does not wait found the identity's lock held. */
  | { readonly kind: "held"; readonly name: Name }
  /** The person denied the sign-in. */
  | { readonly kind: "denied" }
  /** The login's answer carried no ID token, or one with no `sub`. */
  | { readonly kind: "subject" }
  /** The login was approved as another identity than the one it named: nothing was written. */
  | { readonly kind: "other_subject"; readonly expected: Name; readonly answered: Name }
  /** The login's answer carried no refresh token. */
  | { readonly kind: "no_refresh_token" }
  /** The identity holds no ID token: its issuer's last refresh answered none. */
  | { readonly kind: "no_id_token" }
  /** An access token came with no `expires_in` and no `exp`, or an ID token with no `exp`. */
  | { readonly kind: "no_expiry" }
  /** A token the issuer just issued is good for no longer than the time asked: the seconds it is good for. */
  | { readonly kind: "too_short"; readonly expires_in: number }
  /** An identity's key file is not a key this module wrote. */
  | { readonly kind: "key"; readonly path: string; readonly why: string }
  /**
   * The identity had no key on this host, or one of a former kind — a
   * P-256 key, from before keys were ML-DSA-87 — so a new key was
   * made; and the refresh token, bound to the key that is gone, is
   * spent by no other. The identity must sign in again.
   */
  | { readonly kind: "rekeyed"; readonly name: Name }
  /** The issuer answered an access token not bound to the identity's key. */
  | { readonly kind: "unbound"; readonly name: Name };

/** Which, by itself. */
export type IdentityErrorKind = IdentityErrorDetail["kind"];

/** What the `Identities` fail with: the Rust `identities::Error`. */
export class IdentityError extends Error {
  /** Which. */
  readonly kind: IdentityErrorKind;
  /** Which, and what it names. */
  readonly detail: IdentityErrorDetail;

  constructor(detail: IdentityErrorDetail, cause?: unknown) {
    super(message(detail, cause), cause === undefined ? undefined : { cause });
    this.name = "IdentityError";
    this.kind = detail.kind;
    this.detail = detail;
  }
}

/** What each says, as the Rust's `Display` says it. */
function message(detail: IdentityErrorDetail, cause: unknown): string {
  const why = cause instanceof Error ? cause.message : String(cause);
  switch (detail.kind) {
    case "io":
      return `\`${detail.path}\` could not be used: ${why}`;
    case "lock":
      return `an identity's lock could not be taken: ${why}`;
    case "json":
      return `\`${detail.path}\` is not an identity: ${why}`;
    case "missing":
      return `there is no identity ${nameText(detail.name)} on this host`;
    case "http":
      return `the issuer could not be asked: ${why}`;
    case "discovery":
      return `the issuer's discovery document is not usable: ${detail.why}`;
    case "issuer":
      return `\`${detail.issuer}\` is not an https issuer, nor an http one on this host`;
    case "answer":
      return `\`${detail.url}\` answered ${detail.status} with what is not OAuth: ${detail.body}`;
    case "refused":
      return detail.description === null ? `the issuer refused, \`${detail.code}\`` : `the issuer refused, \`${detail.code}\`: ${detail.description}`;
    case "signed_out":
      return `the identity ${nameText(detail.name)} is signed out; it logs in again`;
    case "expired":
      return "the sign-in expired before it was approved";
    case "held":
      return `${nameText(detail.name)} is held by another login or reader`;
    case "denied":
      return "the sign-in was denied";
    case "subject":
      return "the login's answer named no subject";
    case "other_subject":
      return `the login for ${nameText(detail.expected)} was approved as ${nameText(detail.answered)}; nothing was written`;
    case "no_refresh_token":
      return "the login's answer carried no refresh token";
    case "no_id_token":
      return "the identity holds no ID token, which its issuer's refresh did not answer: sign in again";
    case "no_expiry":
      return "a token came with no expiry";
    case "too_short":
      return `the issuer's new token is good for ${detail.expires_in} seconds, no longer than was asked`;
    case "key":
      return `\`${detail.path}\` is not an identity's key: ${detail.why}`;
    case "rekeyed":
      return `the identity ${nameText(detail.name)} has no ML-DSA-87 key on this host (its key was missing or of a former kind, such as P-256), so its refresh token cannot be spent: the identity must sign in again`;
    case "unbound":
      return `the issuer of ${nameText(detail.name)} answered an access token that is not bound to the identity's key: it cannot be presented`;
  }
}

/** The Rust module's name for it: `identities`'s `Error`. */
export { IdentityError as Error };
