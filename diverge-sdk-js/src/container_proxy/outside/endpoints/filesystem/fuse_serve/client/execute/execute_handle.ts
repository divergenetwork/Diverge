// The FUSE serve scope, held: asks one at a time, the tree, and the
// cancel.

import { decodeServerFrame } from "../../../../../../../wire/frame/server.js";
import type { Channel } from "../../../../../../../wire/client/channel.js";
import type { Handle } from "../../../../../../../wire/client/handle.js";
import type { Receiver } from "../../../../../../../wire/client/receiver.js";
import type * as mount from "../../../../fuse/mount/server/channel_request/frame.js";
import * as channel_request from "../channel_request/frame.js";
import { AskError } from "./error.js";

/**
 * A served subtree, as the server holds it: every `ask` is one
 * channel, one answer, and `cancel` is the end.
 *
 * One handle serves a relay that answers asks as they come and
 * cancels the scope from the loop that heard the cancel: the scope's
 * own stream, which carries nothing after the serving but the finish,
 * is kept for the cancel to read.
 */
export class ExecuteHandle {
  readonly #handle: Handle;
  readonly #scope: number;
  /** The scope's main stream after the serving: quiet until the finish that answers the cancel, or the connection's end. */
  readonly #finish: Receiver<Uint8Array>;
  #finished: Promise<void> | undefined;

  constructor(handle: Handle, scope: number, finish: Receiver<Uint8Array>) {
    this.#handle = handle;
    this.#scope = scope;
    this.#finish = finish;
  }

  /** The scope's number, as this end minted it. */
  get scope(): number {
    return this.#scope;
  }

  /**
   * One ask, and its one answer: the bytes of the proxy's channel
   * response, which are that ask's own frame — a `stat`, a `read`, a
   * `list` or an `ack` — for the server to decode, or to relay as they
   * are. Every path in an ask is relative to the subtree. Asks may be
   * in flight at once: each is its own channel, and the proxy answers
   * each on its own.
   */
  ask(ask: mount.Frame): Promise<Uint8Array> {
    let payload: Uint8Array;
    try {
      payload = channel_request.encode({ ask });
    } catch (cause) {
      return Promise.reject(new AskError("encode", cause));
    }
    return this.relay(payload);
  }

  /**
   * One ask as it arrived from elsewhere, and its one answer as it
   * comes: `ask` is the payload of a FUSE serve channel request — an
   * ask of a `containers.fuse_serve` scope, tag and all — sent to the
   * proxy unread, and the bytes back are the proxy's channel response,
   * unread. What a provider does for every ask of a container FUSE
   * serve.
   */
  async relay(ask: Uint8Array): Promise<Uint8Array> {
    let channel;
    try {
      channel = await this.#handle.sendChannelRequest(this.#scope, ask);
    } catch (cause) {
      throw new AskError("send", cause);
    }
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
        // One frame is the answer; the finish behind it is taken and let go of.
        channel.responseReceiver.disarm();
        return frame.payload;
      }
      if (frame.kind === "channel_response_finish") {
        throw new AskError("unserved");
      }
    }
  }

  /**
   * The tree of the subtree as the container holds it, and then every
   * change in it: the filetree channel, opened, whose responses are
   * `server.channel_response.filetree` frames — one snapshot, then one
   * per change — for as long as the scope lives, and whose finish comes
   * with the scope's. Any number may be open at once.
   */
  async filetree(): Promise<Channel> {
    try {
      return await this.#handle.sendChannelRequest(this.#scope, channel_request.encode("filetree"));
    } catch (cause) {
      throw new AskError("send", cause);
    }
  }

  /**
   * Cancel the serve: the cancel goes out, and this waits for the
   * scope's finish — the proxy's, after the asks still in flight are
   * answered and every filetree channel is finished — or the
   * connection's end. Nothing is answered on the cancel's own channel.
   * A second cancel waits for the same finish.
   */
  cancel(): Promise<void> {
    this.#finished ??= this.#cancel();
    return this.#finished;
  }

  async #cancel(): Promise<void> {
    await this.#handle.sendChannelRequest(this.#scope, channel_request.encode("cancel")).then(
      (channel) => channel.responseReceiver.letGo(),
      () => undefined,
    );
    for (;;) {
      const bytes = await this.#finish.next();
      if (bytes === undefined) {
        return;
      }
      try {
        if (decodeServerFrame(bytes).kind === "response_finish") {
          return;
        }
      } catch {
        continue;
      }
    }
  }
}
