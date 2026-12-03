// Writing to a terminal.

import type { Handle } from "../../../../../../wire/client/handle.js";
import type { Open } from "../../../../../../shared/containers/terminal/open/open.js";
import * as channel_request from "../channel_request/frame.js";

/**
 * The way into a terminal while its output streams: each call one
 * channel request, resolving once the proxy has done it — the proxy
 * finishes the channel once it has, and waiting for that is what
 * keeps the next in order.
 */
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

  /** Write `bytes` to the terminal. */
  stdin(bytes: Uint8Array): Promise<void> {
    return this.#send({ stdin: bytes });
  }

  /** Set the terminal's size. */
  resize(size: Open): Promise<void> {
    return this.#send({ resize: size });
  }

  /** Kill the shell: the proxy finishes the scope. */
  cancel(): Promise<void> {
    return this.#send("cancel");
  }

  async #send(frame: channel_request.Frame): Promise<void> {
    const channel = await this.#handle.sendChannelRequest(this.#scope, channel_request.encode(frame));
    while ((await channel.responseReceiver.next()) !== undefined) {
      // Everything up to the channel's end is taken: its finish is the proxy done.
    }
  }
}
