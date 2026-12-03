// Why an account could not be listed, signed in, or asked as.

import { type Account, accountText } from "./account.js";

/** What went wrong, and what it names: the Rust `identity_diverge_network::Error`'s variants. */
export type AccountErrorDetail =
  /** A folder or a file could not be made, read or written. */
  | { readonly kind: "io"; readonly path: string }
  /** An account's lock could not be taken. */
  | { readonly kind: "lock" }
  /** An account could not be written as JSON, or its file is not one this module wrote. */
  | { readonly kind: "json" }
  /** The word names no issuer: the word, and the ones there are. */
  | { readonly kind: "issuer"; readonly named: string; readonly known: readonly string[] }
  /** An issuer, or `identity.diverge.network`, could not be reached, or its answer read. */
  | { readonly kind: "http" }
  /** An endpoint answered with a body that is neither its answer nor a refusal. */
  | { readonly kind: "answer"; readonly url: string; readonly status: number; readonly body: string }
  /** The issuer refused: its error code, and what it said. */
  | { readonly kind: "refused"; readonly code: string; readonly description: string | null }
  /** `identity.diverge.network` refused: the status, its error code, and what it said. */
  | { readonly kind: "service"; readonly status: number; readonly code: string; readonly description: string | null }
  /** Where `identity.diverge.network` is, is no URL a request can be made to. */
  | { readonly kind: "address"; readonly address: string }
  /** The subject is not `<username>.<name>`. */
  | { readonly kind: "subject"; readonly subject: string }
  /** There is no such account on this host. */
  | { readonly kind: "missing"; readonly account: Account }
  /** The account's tokens are no longer good at its issuer: it signs in again. */
  | { readonly kind: "signed_out"; readonly account: Account }
  /** The device code expired before a person decided. */
  | { readonly kind: "expired" }
  /** The person denied the sign-in. */
  | { readonly kind: "denied" }
  /** The issuer's answer named no user, or one whose id cannot name a file. */
  | { readonly kind: "id" };

/** Which, by itself. */
export type AccountErrorKind = AccountErrorDetail["kind"];

/** What the `Accounts` fail with. */
export class AccountError extends Error {
  /** Which. */
  readonly kind: AccountErrorKind;
  /** Which, and what it names. */
  readonly detail: AccountErrorDetail;

  constructor(detail: AccountErrorDetail, cause?: unknown) {
    super(message(detail, cause), cause === undefined ? undefined : { cause });
    this.name = "AccountError";
    this.kind = detail.kind;
    this.detail = detail;
  }
}

/** What each says, as the Rust's `Display` says it. */
function message(detail: AccountErrorDetail, cause: unknown): string {
  const why = cause instanceof Error ? cause.message : String(cause);
  switch (detail.kind) {
    case "io":
      return `\`${detail.path}\` could not be used: ${why}`;
    case "lock":
      return `an account's lock could not be taken: ${why}`;
    case "json":
      return `an account's file could not be written or read: ${why}`;
    case "issuer":
      return `\`${detail.named}\` is no issuer: the issuers are ${detail.known.join(", ")}`;
    case "http":
      return `the request could not be made: ${why}`;
    case "answer":
      return `\`${detail.url}\` answered ${detail.status} with what could not be read: ${detail.body}`;
    case "refused":
      return detail.description === null ? `the issuer refused, \`${detail.code}\`` : `the issuer refused, \`${detail.code}\`: ${detail.description}`;
    case "service":
      return detail.description === null
        ? `identity.diverge.network refused, ${detail.status} \`${detail.code}\``
        : `identity.diverge.network refused, ${detail.status} \`${detail.code}\`: ${detail.description}`;
    case "address":
      return `\`${detail.address}\` is no address identity.diverge.network can be asked at`;
    case "subject":
      return `\`${detail.subject}\` is no subject of identity.diverge.network: one is \`<username>.<name>\`, split at its first period`;
    case "missing":
      return `there is no account \`${accountText(detail.account)}\` on this host`;
    case "signed_out":
      return `the account \`${accountText(detail.account)}\` is signed out at its issuer; it logs in again`;
    case "expired":
      return "the sign-in expired before it was approved";
    case "denied":
      return "the sign-in was denied";
    case "id":
      return "the issuer's answer named no user";
  }
}

/** The Rust module's name for it: `identity_diverge_network`'s `Error`. */
export { AccountError as Error };
