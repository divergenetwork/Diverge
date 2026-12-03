// The container FUSE serve scope, held: asks one at a time, the tree,
// and the cancel.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Channel, Handle, Scope } from "../../../../../../wire/client/index.js";
import type * as mount from "../../../../../../container_proxy/outside/endpoints/fuse/mount/server/channel_request/frame.js";
import * as channel_request from "../channel_request/index.js";
import { AskError } from "./error.js";

/**
 * A served container, as the caller holds it: every `ask` is one
 * channel, one answer, and `cancel` is the end. Nothing happens on
 * its own: dropping it sends nothing.
 */
export class ExecuteHandle {
  readonly #handle: Handle;
  readonly #scope: Scope;

  constructor(handle: Handle, scope: Scope) {
    this.#handle = handle;
    this.#scope = scope;
  }

  /** The scope's number, for a caller that keeps its own books. */
  get scope(): number {
    return this.#scope.scope;
  }

  /**
   * One ask, and its one answer: the bytes of the provider's channel
   * response, which are that ask's own frame — a `stat`, a `read`, a
   * `list` or an `ack` of `shared.containers.fuse` — for the caller
   * to decode, or to relay as they are. Every path in an ask is
   * relative to the subtree the request named. Asks may be in flight
   * at once: each is its own channel.
   */
  async ask(ask: mount.Frame): Promise<Uint8Array> {
    let payload;
    try {
      payload = channel_request.encode({ ask });
    } catch (cause) {
      throw new AskError("encode", cause);
    }
    let channel;
    try {
      channel = await this.#handle.sendChannelRequest(this.scope, payload);
    } catch (cause) {
      throw new AskError("send", cause);
    }
    try {
      for (;;) {
        const bytes = await channel.responseReceiver.next();
        if (bytes === undefined) {
          throw new AskError("closed");
        }
        let frame;
        try {
          frame = decodeServerFrame(bytes);
        } catch {
          continue;
        }
        if (frame.kind === "channel_response") {
          return frame.payload;
        }
        if (frame.kind === "channel_response_finish") {
          throw new AskError("unserved");
        }
      }
    } finally {
      // One answer is all the channel carries; its finish is taken and let go of.
      channel.responseReceiver.disarm();
    }
  }

  /**
   * The tree of the subtree as the container holds it, and then its
   * changes: the filetree channel, opened, whose responses are
   * `server.channel_response.filetree` frames — one snapshot, then one
   * per change, the serve's own and the program's alike — for as long
   * as the scope lives, and whose finish comes with the scope's. Any
   * number may be open at once.
   */
  async filetree(): Promise<Channel> {
    try {
      return await this.#handle.sendChannelRequest(this.scope, channel_request.encode("filetree"));
    } catch (cause) {
      throw new AskError("send", cause);
    }
  }

  /**
   * Cancel the serve: the cancel goes out, and this waits for the
   * scope's finish — the provider's, after the asks still in flight
   * are answered — or the connection's end. Nothing is answered on the
   * cancel's own channel.
   */
  async cancel(): Promise<void> {
    try {
      const channel = await this.#handle.sendChannelRequest(this.scope, channel_request.encode("cancel"));
      channel.responseReceiver.disarm();
    } catch {
      // The scope, or the connection, is gone already: its end is read below.
    }
    for (;;) {
      const bytes = await this.#scope.responseReceiver.next();
      if (bytes === undefined) {
        return;
      }
      try {
        if (decodeServerFrame(bytes).kind === "response_finish") {
          return;
        }
      } catch {
        // Read past.
      }
    }
  }
}
