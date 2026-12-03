// An accept scope, held.

import type { Handle } from "../../../../../../wire/client/handle.js";
import type { Receiver } from "../../../../../../wire/client/receiver.js";
import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Identity } from "../../../../../../shared/identity.js";
import * as channel_request from "../channel_request/index.js";

/** How an accept ended. */
export type End =
  /** The finish came: the cancel was answered, or the provider ended the accept. */
  | "finished"
  /** The connection ended before the finish. */
  | "closed";

/**
 * The scope an accept opened, held for as long as the daemon
 * accepts: the identity the provider knows the daemon by, the cancel,
 * and the end. The task answering the provider's announcements runs
 * until the scope's request stream ends.
 *
 * Letting go of it is `cancel`: a JavaScript value has no drop, so
 * the accept goes on until the cancel, the provider's own ending, or
 * the connection's.
 */
export class Accepting {
  /** The identity the provider authorized the daemon's connection under: what connectors name it by. */
  readonly identity: Identity;
  readonly #handle: Handle;
  readonly #scope: number;
  readonly #responses: Receiver<Uint8Array>;

  constructor(identity: Identity, handle: Handle, scope: number, responses: Receiver<Uint8Array>) {
    this.identity = identity;
    this.#handle = handle;
    this.#scope = scope;
    this.#responses = responses;
  }

  /** The scope's number. */
  get scope(): number {
    return this.#scope;
  }

  /**
   * Cancel the accept: stop accepting. The channel this opens is
   * answered with a bare finish, read by nobody; what follows is the
   * scope's own finish, on `wait`. A channel that will not open is
   * the handle's `SendError`.
   */
  async cancel(): Promise<void> {
    const channel = await this.#handle.sendChannelRequest(this.#scope, channel_request.encode("cancel"));
    channel.responseReceiver.letGo();
  }

  /** The accept's end: the finish, after the cancel or at the provider's own ending, or the connection going first. */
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
