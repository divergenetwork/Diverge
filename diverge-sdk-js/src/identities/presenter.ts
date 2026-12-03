// One identity presented, and the other end held to its key.

import type { Authenticator, Judged, Peer, Presented } from "../wire/client/authenticator.js";
import type { Identities } from "./identities.js";
import type { Name } from "./name.js";
import { VALID_FOR } from "./own.js";
import { KeySets } from "./verify/key_sets.js";

/** How long a key set is held, in seconds, where its issuer names no `max-age`. */
const KEYS_FOR = 60 * 60;

/**
 * The handshake's side of a program that dials as one identity and
 * admits nobody — a command line, an app: a `wire.client.Authenticator`
 * for `wire.client.dial`. The rules, the Rust's:
 *
 * 1. **Presenting.** The identity's access token, good for at least
 *    `VALID_FOR`, and the identity's key on this host, which the token
 *    is bound to.
 * 2. **Verifying.** The other end's token is verified against its
 *    issuer's keys, and must be bound to a key.
 * 3. **Expecting.** Where the program was told which identity to
 *    expect, the token must be that identity's: its issuer is the only
 *    one trusted, and nothing is fetched for a token claiming another.
 * 4. **Expecting nobody.** Any identity whose token verifies is taken.
 */
export class Presenter implements Authenticator {
  readonly #identities: Identities;
  readonly #name: Name;
  readonly #keySets: KeySets;
  readonly #expected: Peer | null;

  /** `name`, presented from `identities`, expecting `expected` — rule 3 — or nobody, rule 4. */
  constructor(identities: Identities, name: Name, expected: Peer | null = null, keySets: KeySets = new KeySets(KEYS_FOR)) {
    this.#identities = identities;
    this.#name = name;
    this.#expected = expected;
    this.#keySets = keySets;
  }

  /** This presenter, expecting `expected` at the other end — rule 3 — or nobody, rule 4. */
  expecting(expected: Peer | null): Presenter {
    return new Presenter(this.#identities, this.#name, expected, this.#keySets);
  }

  /** Rule 1. */
  async present(): Promise<Presented> {
    const { token, key } = await this.#identities.presentation(this.#name, VALID_FOR);
    return { token: token.expose(), key: key.public(), sign: (message) => key.sign(message) };
  }

  /** Rules 2 to 4. */
  async verify(token: string): Promise<Judged> {
    const expected = this.#expected;
    const verified = await this.#keySets.verify(token, (issuer) => expected === null || expected.issuer === issuer, null);
    const peer: Peer = { issuer: verified.issuer, subject: verified.subject };
    if (expected !== null && (expected.issuer !== peer.issuer || expected.subject !== peer.subject)) {
      throw new Error("the other end is not the identity expected there");
    }
    return { peer, thumbprint: verified.thumbprint };
  }
}
