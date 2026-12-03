// A daemon connection, open.

import type { SocketHandle } from "../../../../../../wire/client/socket_handle.js";
import type { Peer } from "../../../../../../wire/handshake/peer.js";

/**
 * A connection to another daemon, carried inside a connect scope: a
 * handle on it, which is a client of the daemon protocol like any on
 * a socket, the acceptor its handshake verified, and the connection's
 * end.
 *
 * `close` hangs up: the frames channel is finished, and the connect
 * scope let go of, which sends its cancel. The acceptor hanging up,
 * or the provider ending the scope, is what `ended` resolves on, and
 * every request on the handle fails from then on.
 */
export class Connected {
  /** The daemon reached, as a client reaches one. */
  readonly handle: SocketHandle;
  /** The acceptor, verified. */
  readonly peer: Peer;
  readonly #ended: Promise<void>;
  #isEnded = false;

  constructor(handle: SocketHandle, peer: Peer, ended: Promise<unknown>) {
    this.handle = handle;
    this.peer = peer;
    this.#ended = ended.then(
      () => {
        this.#isEnded = true;
      },
      () => {
        this.#isEnded = true;
      },
    );
  }

  /** Resolves when the connection has ended: the acceptor hung up, the provider ended the scope, or the provider's connection went. */
  ended(): Promise<void> {
    return this.#ended;
  }

  /** Whether the connection has ended. */
  isEnded(): boolean {
    return this.#isEnded;
  }

  /** Hang up: what dropping the Rust's handle is. */
  close(): void {
    this.handle.close();
  }
}
