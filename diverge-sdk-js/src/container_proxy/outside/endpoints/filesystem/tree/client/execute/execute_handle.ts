// The one thing the server says to a running tree.

import type { Handle } from "../../../../../../../wire/client/handle.js";
import * as channel_request from "../channel_request/frame.js";

/**
 * A running tree: the handle and the scope's number, which is all that
 * cancelling it needs. Ending a tree is something the server says
 * rather than something that happens when a value is let go of.
 */
export class ExecuteHandle {
  readonly #handle: Handle;
  readonly #scope: number;

  constructor(handle: Handle, scope: number) {
    this.#handle = handle;
    this.#scope = scope;
  }

  /** The scope's number, as this end minted it. */
  get scope(): number {
    return this.#scope;
  }

  /**
   * Cancel the watch. The channel this opens is answered with a bare
   * finish, read by nobody; what follows is the scope's own finish,
   * which ends the stream.
   */
  async cancel(): Promise<void> {
    const channel = await this.#handle.sendChannelRequest(this.#scope, channel_request.encode(null));
    channel.responseReceiver.letGo();
  }
}
