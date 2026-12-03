// Cancelling an exec.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as channel_request from "../channel_request/frame.js";

/** The way to cancel a command while its output streams. */
export class ExecuteHandle {
  readonly #handle: Handle;
  readonly #scope: number;

  constructor(handle: Handle, scope: number) {
    this.#handle = handle;
    this.#scope = scope;
  }

  /** The scope's number. */
  get scope(): number {
    return this.#scope;
  }

  /** Cancel the command: the proxy kills it and finishes the scope. */
  async cancel(): Promise<void> {
    const channel = await this.#handle.sendChannelRequest(this.#scope, channel_request.encode(null));
    channel.responseReceiver.letGo();
  }
}
