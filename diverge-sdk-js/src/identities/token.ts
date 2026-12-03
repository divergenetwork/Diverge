// A token, handed out.

/**
 * An access token or an ID token, good until `expires`.
 *
 * It has no way out but `expose`: it serializes, prints and inspects
 * as `Token(<hidden>)`.
 */
export class Token {
  readonly #value: string;
  /** When it stops being good, in seconds since the Unix epoch. */
  readonly expires: number;

  /** The token `value`, good until `expires`. */
  constructor(value: string, expires: number) {
    this.#value = value;
    this.expires = expires;
  }

  /** The token itself, for the wire. */
  expose(): string {
    return this.#value;
  }

  /** Never the token. */
  toString(): string {
    return "Token(<hidden>)";
  }

  /** Never the token. */
  toJSON(): string {
    return "Token(<hidden>)";
  }

  /** Never the token. */
  [Symbol.for("nodejs.util.inspect.custom")](): string {
    return "Token(<hidden>)";
  }
}
