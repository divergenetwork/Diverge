// A channel this end opened, read as the stream of what answers it.

import { answer } from "./answer.js";
import type { Channel } from "./channel.js";
import type { ScopeHandle } from "./scope_handle.js";

/** The channel closed without its finish: whatever was being sent did not all arrive. */
export class Unfinished extends Error {
  constructor() {
    super("the channel closed without its finish");
    this.name = "Unfinished";
  }
}

/**
 * The payloads a client sends back on one server-opened channel, in
 * order, until its finish. Every item is one response's payload, a
 * view into the frame it arrived in. The stream ends at the finish; a
 * receiver that closes without one — the connection or the scope went
 * first — throws `Unfinished` once and ends, so a reader can tell
 * content that is whole from content that stopped.
 */
export class Answers implements AsyncIterable<Uint8Array> {
  #first: Uint8Array | undefined;
  #channel: Channel | undefined;

  private constructor(first: Uint8Array | undefined, channel: Channel) {
    this.#first = first;
    this.#channel = channel;
  }

  /** Open the channel `payload` asks for; the stream is its answers. */
  static async open(scope: ScopeHandle, payload: Uint8Array): Promise<Answers> {
    return new Answers(undefined, await scope.sendChannelRequest(payload));
  }

  /**
   * Open the channel and wait for its first answer: `undefined` for a
   * finish before any — the wire's could-not-serve — or a client that
   * is gone; otherwise the stream, that first answer at its front.
   */
  static async first(scope: ScopeHandle, payload: Uint8Array): Promise<Answers | undefined> {
    const channel = await scope.sendChannelRequest(payload);
    for (;;) {
      const bytes = await channel.responseReceiver.next();
      if (bytes === undefined) {
        return undefined;
      }
      const read = answer(bytes);
      if (read?.kind === "frame") {
        return new Answers(read.payload, channel);
      }
      if (read?.kind === "finish") {
        return undefined;
      }
    }
  }

  /** The next payload; `undefined` at the finish; `Unfinished` thrown, once, for a channel that closed without one. */
  async next(): Promise<Uint8Array | undefined> {
    const first = this.#first;
    if (first !== undefined) {
      this.#first = undefined;
      return first;
    }
    for (;;) {
      const channel = this.#channel;
      if (channel === undefined) {
        return undefined;
      }
      const bytes = await channel.responseReceiver.next();
      if (bytes === undefined) {
        this.#channel = undefined;
        throw new Unfinished();
      }
      const read = answer(bytes);
      if (read?.kind === "frame") {
        return read.payload;
      }
      if (read?.kind === "finish") {
        this.#channel = undefined;
        return undefined;
      }
    }
  }

  async *[Symbol.asyncIterator](): AsyncIterator<Uint8Array> {
    for (;;) {
      const payload = await this.next();
      if (payload === undefined) {
        return;
      }
      yield payload;
    }
  }

  /**
   * Take every answer still to come and keep none of it, to the
   * channel's finish. The rules:
   *
   * 1. This end sends its client no cancel, and a stream it stopped
   *    reading would leave its sender without room, waiting. So it
   *    goes on taking: every frame is taken as it comes, which gives
   *    its room back, and dropped.
   * 2. It ends where the stream does: at the channel's finish, or at
   *    the scope's or the connection's end.
   * 3. The sender stops of its own accord, at the outcome it is given.
   */
  async discard(): Promise<void> {
    this.#first = undefined;
    const channel = this.#channel;
    this.#channel = undefined;
    await channel?.discard();
  }
}
