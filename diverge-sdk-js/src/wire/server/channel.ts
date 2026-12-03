// One channel a server opened inside a scope, and what comes back.

import type { Receiver } from "../client/receiver.js";
import { answer } from "./answer.js";

/**
 * A channel this end opened inside a scope, and what comes back on it:
 * what `ScopeHandle.sendChannelRequest` gives back. The request has
 * gone out, and the session is holding the other end of
 * `responseReceiver`.
 *
 * The number is this end's. The client counts its own channels
 * separately and from zero, so a client's channel `1` and this one are
 * unrelated — which is why they never share a stream.
 *
 * Read it or let go of it. `responseReceiver` holds one frame ahead of
 * its reader, and the client sends the next only when this end has
 * taken the last (see `../credit.ts`). Letting go of it — `close` —
 * sends the client nothing: no server cancels what its client answers
 * (see `../cancel.ts`), and what the client still sends on the channel
 * is discarded where it lands.
 */
export class Channel {
  /** The channel's number, chosen by this end; meaningful only inside the scope it was opened in. */
  readonly channel: number;
  /** The client's answer, frame by frame: whole frames, headers included, to the finish; closing without one means the connection went first, or the scope did. */
  readonly responseReceiver: Receiver<Uint8Array>;

  constructor(channel: number, responseReceiver: Receiver<Uint8Array>) {
    this.channel = channel;
    this.responseReceiver = responseReceiver;
  }

  /**
   * Take every answer still to come and keep none of it, to the
   * channel's finish. The rules:
   *
   * 1. This end sends its client no cancel, and an answer it stopped
   *    reading would leave the client without room, waiting. So it
   *    goes on taking: every frame is taken as it comes, which gives
   *    its room back, and dropped.
   * 2. It ends where the answer does: at the channel's finish, or at
   *    the scope's or the connection's end.
   * 3. The client stops of its own accord, at the outcome it is given.
   */
  async discard(): Promise<void> {
    for (;;) {
      const bytes = await this.responseReceiver.next();
      if (bytes === undefined || answer(bytes)?.kind === "finish") {
        return;
      }
    }
  }

  /** Let go of the channel: what is queued is dropped and nothing more is read. The client is told nothing. */
  close(): void {
    this.responseReceiver.letGo();
  }
}
