// Why a token is not accepted.

/** What went wrong, and what it names: the Rust `VerifyError`'s variants. */
export type VerifyErrorDetail =
  /** The token is not a JWT with an `iss` and a header naming a `kid`. */
  | { readonly kind: "malformed" }
  /** The token's issuer is not one the caller trusts. */
  | { readonly kind: "untrusted"; readonly issuer: string }
  /** The token's `alg` is not one a key set checks. */
  | { readonly kind: "algorithm"; readonly alg: string }
  /** The issuer's key set holds no key of the token's `kid`. */
  | { readonly kind: "unknown_key"; readonly issuer: string; readonly kid: string }
  /** The issuer's key set could not be fetched: why. */
  | { readonly kind: "fetch"; readonly why: string }
  /** The signature or a claim did not check: why. */
  | { readonly kind: "invalid"; readonly why: string }
  /** The token is bound to no key. */
  | { readonly kind: "unbound" };

/** Which, by itself. */
export type VerifyErrorKind = VerifyErrorDetail["kind"];

/** What `KeySets.verify` fails with. */
export class VerifyError extends Error {
  /** Which. */
  readonly kind: VerifyErrorKind;
  /** Which, and what it names. */
  readonly detail: VerifyErrorDetail;

  constructor(detail: VerifyErrorDetail, cause?: unknown) {
    super(message(detail), cause === undefined ? undefined : { cause });
    this.name = "VerifyError";
    this.kind = detail.kind;
    this.detail = detail;
  }
}

/** What each says, as the Rust's `Display` says it. */
function message(detail: VerifyErrorDetail): string {
  switch (detail.kind) {
    case "malformed":
      return "the token is not a JWT with an issuer and a key id";
    case "untrusted":
      return `the issuer \`${detail.issuer}\` is not trusted`;
    case "algorithm":
      return `the algorithm ${detail.alg} is not one a key set checks`;
    case "unknown_key":
      return `\`${detail.issuer}\` has no key \`${detail.kid}\``;
    case "fetch":
      return `the issuer's keys could not be fetched: ${detail.why}`;
    case "invalid":
      return `the token does not check: ${detail.why}`;
    case "unbound":
      return "the token is bound to no key its presenter could prove";
  }
}
