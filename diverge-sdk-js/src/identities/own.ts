// A program's own side of the handshake.

import type { Judged, Peer, Presented } from "../wire/client/authenticator.js";
import { claims } from "./claims.js";
import { Identities } from "./identities.js";
import type { Name } from "./name.js";
import { VerifyError } from "./verify/error.js";
import type { KeySets } from "./verify/key_sets.js";

/** How long a token presented in a handshake is good for, at least, in seconds: one that would expire sooner is refreshed first. */
export const VALID_FOR = 60;

/**
 * A program's own identity — the one it is, whose token it presents on
 * every connection it accepts — and the cache it verifies other ends'
 * tokens by. The rules, the Rust's:
 *
 * 1. **Presenting.** The access token of the identity `own`, bound to
 *    the identity's key on this host, good for longer than `VALID_FOR`
 *    — refreshed first where it is not — and with it that key. A
 *    program with no identity presents nothing.
 * 2. **Trusting.** There is no list of issuers. A program reads whom a
 *    token claims to be — `claimed`, unsigned — and decides whether it
 *    could admit that identity at all; only then is the token's issuer
 *    trusted, for that token alone.
 * 3. **Verifying.** Another end's access token is verified by the
 *    `KeySets`, trusting the one issuer rule 2 arrived at, with no
 *    audience asked for. A token bound to no key is refused.
 *
 * A rejection's message is a reason for a log.
 */
export class Own {
  readonly #identities: Identities;
  readonly #own: Peer | null;
  readonly #keySets: KeySets;

  private constructor(identities: Identities, own: Peer | null, keySets: KeySets) {
    this.#identities = identities;
    this.#own = own;
    this.#keySets = keySets;
  }

  /** The program's identities at `root`, `own` the one it is — or none — verifying by `keySets`. */
  static async open(root: string, own: Peer | null, keySets: KeySets): Promise<Own> {
    return new Own(await Identities.open(root), own, keySets);
  }

  /** Every identity on the host, as the program opened them. */
  identities(): Identities {
    return this.#identities;
  }

  /** The identity this program is, where it has one. */
  identity(): Peer | null {
    return this.#own;
  }

  /** This program's token and its key — rule 1. */
  async present(): Promise<Presented> {
    if (this.#own === null) {
      throw new Error("this program has no identity");
    }
    return this.presentAs({ issuer: this.#own.issuer, subject: this.#own.subject });
  }

  /** The access token of the identity `name`, one of the host's, good for longer than `VALID_FOR`, and that identity's key. */
  async presentAs(name: Name): Promise<Presented> {
    const { token, key } = await this.#identities.presentation(name, VALID_FOR);
    return { token: token.expose(), key: key.public(), sign: (message) => key.sign(message) };
  }

  /** Whom another end's `token` claims to be, its signature unread — rule 2. Nothing is fetched. */
  claimed(token: string): Peer {
    const read = claims(token);
    if (read === null) {
      throw new VerifyError({ kind: "malformed" });
    }
    if (typeof read.iss !== "string" || typeof read.sub !== "string") {
      throw new VerifyError({ kind: "malformed" });
    }
    return { issuer: read.iss, subject: read.sub };
  }

  /** Another end's `token`, verified as rule 3 verifies one, trusting `issuer` alone. */
  async verifyFrom(token: string, issuer: string): Promise<Judged> {
    const verified = await this.#keySets.verify(token, (trusted) => trusted === issuer, null);
    return { peer: { issuer: verified.issuer, subject: verified.subject }, thumbprint: verified.thumbprint };
  }
}
