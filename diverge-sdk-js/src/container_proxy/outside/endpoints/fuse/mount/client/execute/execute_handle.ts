// The mount scope, held for the proxy's life.

import type { Handle } from "../../../../../../../wire/client/handle.js";

/**
 * The scope of one mount, which the server answers on. The server
 * opens no channel on a mount — the two methods here answer the
 * channels the mount opens, by the proxy's own channel numbers.
 * Copies share the scope.
 *
 * Letting go of it does nothing: no frame is sent. Nothing unmounts a
 * mount: its scope lives as long as the proxy does.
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

  /** One answer on a channel the mount opened, by its number. */
  respond(channel: number, payload: Uint8Array): Promise<void> {
    return this.#handle.sendChannelResponse(this.#scope, channel, payload);
  }

  /** The end of the answers on a channel the mount opened. */
  finish(channel: number): Promise<void> {
    return this.#handle.sendChannelResponseFinish(this.#scope, channel);
  }
}
