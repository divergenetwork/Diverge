// Writing a frontend request's body.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as channel_request from "../channel_request/frame.js";

/**
 * The way into a frontend request while its answer streams: each call
 * one channel request, resolving once the proxy has done it — the
 * proxy finishes the channel once it has, and waiting for that is what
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

  /** Write a piece of the body; resolves once written. */
  body(bytes: Uint8Array): Promise<void> {
    return this.#send({ body: bytes });
  }

  /** End the body; resolves once the program's side is told. */
  end(): Promise<void> {
    return this.#send("end");
  }

  /** Drop the request: the proxy finishes the scope. */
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
