// An expose run scope, held.

import type { Handle } from "../../../../../../wire/client/handle.js";
import type { Receiver } from "../../../../../../wire/client/receiver.js";
import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import * as announced from "../../server/channel_request/index.js";
import * as channel_request from "../channel_request/index.js";
import { Incoming } from "./incoming.js";

/** How an exposure ended. */
export type End =
  /** The finish came: the cancel was answered, or the provider ended the exposure. */
  | "finished"
  /** The connection ended before the finish. */
  | "closed";

/**
 * The scope an expose run opened, held for as long as the path is
 * exposed: every request the provider forwards, the cancel, and the
 * end. `next` is the only reader of the channels the provider opens
 * on the scope, one per request: a holder that stops calling it
 * leaves the provider's requests waiting, each caller's connection
 * with them, until the scope ends. A JavaScript value has no drop:
 * the exposure ends at `cancel`, or with the connection.
 */
export class Exposing implements AsyncIterable<Incoming> {
  readonly #handle: Handle;
  readonly #scope: number;
  readonly #responses: Receiver<Uint8Array>;
  readonly #requests: Receiver<Uint8Array>;

  constructor(handle: Handle, scope: number, responses: Receiver<Uint8Array>, requests: Receiver<Uint8Array>) {
    this.#handle = handle;
    this.#scope = scope;
    this.#responses = responses;
    this.#requests = requests;
  }

  /** The scope's number. */
  get scope(): number {
    return this.#scope;
  }

  /**
   * The next request the provider forwards, or `undefined` once the
   * scope's request stream has ended: the scope finished, or the
   * connection went. A channel the provider opens whose payload does
   * not decode is finished with no response, which declines it, and
   * the next is read.
   */
  async next(): Promise<Incoming | undefined> {
    for (;;) {
      const bytes = await this.#requests.next();
      if (bytes === undefined) {
        return undefined;
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        continue;
      }
      if (frame.kind !== "channel_request") {
        continue;
      }
      try {
        return new Incoming(this.#handle, this.#scope, frame.channel, announced.decode(frame.payload));
      } catch {
        try {
          await this.#handle.sendChannelResponseFinish(this.#scope, frame.channel);
        } catch {
          // The connection is gone, and the next read says so.
        }
      }
    }
  }

  /** Every request the provider forwards, to the scope's end. */
  async *[Symbol.asyncIterator](): AsyncIterator<Incoming> {
    for (;;) {
      const incoming = await this.next();
      if (incoming === undefined) {
        return;
      }
      yield incoming;
    }
  }

  /**
   * Cancel the exposure. The channel this opens is answered with a
   * bare finish, read by nobody; what follows is the scope's own
   * finish, on `wait`. A channel that will not open is the handle's
   * `SendError`.
   */
  async cancel(): Promise<void> {
    const channel = await this.#handle.sendChannelRequest(this.#scope, channel_request.encode("cancel"));
    channel.responseReceiver.letGo();
  }

  /** The exposure's end: the finish, after the cancel, or the connection going first. */
  async wait(): Promise<End> {
    for (;;) {
      const bytes = await this.#responses.next();
      if (bytes === undefined) {
        return "closed";
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        return "closed";
      }
      if (frame.kind === "response_finish") {
        return "finished";
      }
    }
  }
}
