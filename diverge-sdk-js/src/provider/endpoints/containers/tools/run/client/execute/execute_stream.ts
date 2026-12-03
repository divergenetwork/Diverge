// What the container's activity is, off the run's main stream.

import type { Decoded, Scoped } from "../../../../client/scoped.js";
import * as response from "../../server/response/frame.js";
import type { Event } from "./event.js";

/**
 * One main-stream frame as the run's response frame: the two words
 * are items, the provider's error is the end, and the id or the
 * refusal — forbidden after the first response — is read past.
 */
function decode(payload: Uint8Array): Decoded<Event> {
  const frame = response.decode(payload);
  if (frame === "active" || frame === "inactive") {
    return { item: frame };
  }
  if (typeof frame === "object" && "error" in frame) {
    return { error: frame.error };
  }
  return "skip";
}

/**
 * Everything the run's main stream says after the id, for as long as
 * the run lives: the proxy's word whenever an exchange is in flight
 * where none was, and whenever the last in flight has been answered,
 * each one `Event`.
 *
 * Zero or more events, in the order the provider relayed them; then
 * either the end — `next` resolving `undefined`, the run over as it
 * should — or exactly one `WaitError` and the end. Every error is
 * terminal, and it is the same ending `ExecuteHandle.ended` reports.
 *
 * This is the main stream's reader. Nothing else reads it: a run whose
 * activity nobody reads stalls its sender, and its end is never heard
 * — `ended` waits for this. Letting go of it before the run's finish
 * — `close`, or leaving a `for await` early — sends the run's
 * `cancel`, which stops the container; a stream read to its end
 * sends nothing.
 */
export class ExecuteStream implements AsyncIterable<Event> {
  readonly #scoped: Scoped;

  constructor(scoped: Scoped) {
    this.#scoped = scoped;
  }

  /** The next event, or `undefined` at the run's finish. */
  next(): Promise<Event | undefined> {
    return this.#scoped.read(decode);
  }

  /** Read nothing more: the run's main stream is let go of, and its cancel sent where it has not ended. */
  close(): void {
    this.#scoped.letGo();
  }

  /** Reading to the end; leaving the loop early closes it. */
  async *[Symbol.asyncIterator](): AsyncIterator<Event> {
    try {
      for (;;) {
        const event = await this.next();
        if (event === undefined) {
          return;
        }
        yield event;
      }
    } finally {
      this.close();
    }
  }
}
