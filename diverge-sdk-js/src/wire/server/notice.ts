// What a scope tells the session that the session cannot see.
//
// The Rust's `Notice` is a queue from the scopes back to the session;
// in one thread it is these calls, made on the session directly, in
// the order the scope makes them. Not exported from the module, as the
// Rust's is not: a session makes both ends of it.

import type { Outbox } from "../credit.js";
import type { Receiver } from "../client/receiver.js";

/** What one scope's handle tells its session, and how it writes. */
export interface Notice {
  /** One whole frame onto the connection; a write that fails is the connection gone, and is dropped. */
  write(bytes: Uint8Array): void;
  /** Where this end's readers post the credits they owe. */
  readonly outbox: Outbox;
  /** Somewhere to put the client's answer on channel `channel`, arranged before it is asked for; closed at once where the scope is gone. */
  register(channel: number, receiver: Receiver<Uint8Array>): void;
  /** The scope is over, as far as its handle is concerned: its inbox is closed. */
  closed(): void;
  /** This end finished its answer on the client's channel `channel`: that answer's window is done with. */
  answered(channel: number): void;
}

/**
 * Everything it takes to hand out a channel number in one scope: where
 * the next one comes from, and which are spoken for.
 *
 * 1. The counter starts at `0` and pre-increments, so the first
 *    channel is `1`: channel `0` is the scope's own stream.
 * 2. It counts up and steps over anything spoken for, wrapping at the
 *    top rather than stopping there.
 * 3. A number is free again only once the client FINISHED its answer
 *    on it — the client saying it sends nothing more under it — and
 *    never when a reader let go of the channel: the client was never
 *    told that, so a number freed on it could route the old channel's
 *    late frames into a new one.
 */
export class Minter {
  #counter = 0;
  readonly #channels = new Set<number>();

  /** Take the next free channel number, and claim it. */
  mint(): number {
    for (;;) {
      this.#counter = this.#counter >= 0xffff_ffff ? 1 : this.#counter + 1;
      if (!this.#channels.has(this.#counter)) {
        this.#channels.add(this.#counter);
        return this.#counter;
      }
    }
  }

  /** The client finished its answer on `channel`: the number is free (rule 3). */
  free(channel: number): void {
    this.#channels.delete(channel);
  }
}
