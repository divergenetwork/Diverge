// One frame ahead: how a reader keeps its sender from outrunning it.

import { SendError } from "./error.js";

/**
 * What a credit says, as the one byte of its payload: room for one
 * more frame, on one of the two kinds of stream.
 *
 * The rules, the same on every stream in either direction:
 *
 * 1. Every stream opens with room for exactly one frame.
 * 2. A sender sends a response, a channel request or a channel
 *    response only while it has room, and sending spends it; without
 *    room it waits (`Window.take`). Only that stream waits.
 * 3. A finish needs no room and never waits: a reader's queue holds
 *    at most one frame and the finish behind it (`DEPTH`).
 * 4. The reader gives room back (`RESPONSES`, `REQUESTS`) when its
 *    consumer TAKES a frame off the queue. A credit says that and
 *    nothing else.
 * 5. A reader that reads no more sends nothing for it: its stream
 *    stays open, and its sender holds no room. What stops a sender is
 *    a cancel (`../cancel.ts`), a frame of the thing it stops, which
 *    a reader that is let go of sends of its own accord where its
 *    stream has one (`Receiver.arm`).
 * 6. A cancel needs no room and never waits, as a finish does not.
 * 7. A frame that arrives on a stream whose queue is full broke rule 2,
 *    and ends the connection. A credit for a stream the sender does not
 *    know is nothing.
 * 8. A scope that finishes or is cancelled, or a connection that
 *    ends, ends every window under it, and a send waiting on one
 *    fails.
 */
export const RESPONSES = 0;
/** Room for one more channel request in the scope. */
export const REQUESTS = 1;

/** How many frames a reader's queue holds: one frame, and its finish (rule 3). */
export const DEPTH = 2;

/** One outgoing stream's room. */
export class Window {
  #room = 1;
  #ended: "scope" | "connection" | null = null;
  readonly #waiting: Array<() => void> = [];

  /** Wait for room and spend it (rule 2); a `SendError` with no stream (rule 8). */
  async take(): Promise<void> {
    for (;;) {
      if (this.#ended !== null) {
        throw new SendError(this.#ended);
      }
      if (this.#room > 0) {
        this.#room -= 1;
        return;
      }
      await new Promise<void>((resolve) => this.#waiting.push(resolve));
    }
  }

  /** A credit arrived: room for one more (rule 4). */
  credit(): void {
    this.#room += 1;
    this.#wake();
  }

  /** Rule 8. The first ending stands. */
  end(why: "scope" | "connection"): void {
    this.#ended ??= why;
    this.#wake();
  }

  #wake(): void {
    for (const resolve of this.#waiting.splice(0)) {
      resolve();
    }
  }
}
