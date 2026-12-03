// A token, verified.

/** Who a verified token names, by what key, and until when. */
export interface Verified {
  /** Its `iss`. */
  readonly issuer: string;
  /** Its `sub`. */
  readonly subject: string;
  /** Its `exp`, in seconds since the Unix epoch. */
  readonly expires: number;
  /** The thumbprint of the key it is bound to, its `cnf.jkt`: thirty-two bytes. */
  readonly thumbprint: Uint8Array;
}
