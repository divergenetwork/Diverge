// The channels a proxy opens on a scope, as a stream.

import { decodeServerFrame } from "../../../wire/frame/server.js";
import type { Receiver } from "../../../wire/client/receiver.js";

/**
 * Every channel the proxy opens on one scope, as it opens it: the
 * proxy's channel number, and the ask decoded — or `undefined` for a
 * payload this end cannot read, which is a channel to finish with
 * nothing before the finish, the wire's could-not-serve.
 *
 * Read off the scope's inbox. Ends when the inbox does: the router has
 * closed the scope, which is the proxy gone. A frame in the inbox that
 * is not a channel request is skipped — nothing else arrives there —
 * and the decoder is the scope's own, because each scope's asks are
 * its own type. Asks that are not read are asks nobody answers, and
 * each one waiting holds back the proxy's next.
 */
export class Asks<A> implements AsyncIterable<readonly [number, A | undefined]> {
  #receiver: Receiver<Uint8Array> | undefined;
  readonly #decode: (payload: Uint8Array) => A | undefined;

  constructor(receiver: Receiver<Uint8Array>, decode: (payload: Uint8Array) => A | undefined) {
    this.#receiver = receiver;
    this.#decode = decode;
  }

  /** The next ask and the channel it came on, or `undefined` once the scope is gone. */
  async next(): Promise<readonly [number, A | undefined] | undefined> {
    for (;;) {
      const receiver = this.#receiver;
      if (receiver === undefined) {
        return undefined;
      }
      const bytes = await receiver.next();
      if (bytes === undefined) {
        this.#receiver = undefined;
        return undefined;
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        continue;
      }
      if (frame.kind === "channel_request") {
        let ask: A | undefined;
        try {
          ask = this.#decode(frame.payload);
        } catch {
          ask = undefined;
        }
        return [frame.channel, ask];
      }
    }
  }

  /** Read nothing more: the scope's inbox is let go of. */
  close(): void {
    this.#receiver?.letGo();
    this.#receiver = undefined;
  }

  /** Reading to the end; leaving the loop early closes it. */
  async *[Symbol.asyncIterator](): AsyncIterator<readonly [number, A | undefined]> {
    try {
      for (;;) {
        const ask = await this.next();
        if (ask === undefined) {
          return;
        }
        yield ask;
      }
    } finally {
      this.close();
    }
  }
}
