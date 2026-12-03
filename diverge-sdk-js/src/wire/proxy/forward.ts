// One receiver's frames, delivered to the page, then the end.

import type { Receiver } from "../client/receiver.js";

/**
 * Deliver every frame `receiver` yields, then the end. The rules:
 *
 * 1. Every frame is delivered as itself, whole, in the order the
 *    receiver yielded it.
 * 2. When the receiver closes — the router forwarded a finish and
 *    closed it, the scope ended, or the connection ended — `undefined`
 *    is delivered exactly once, the end, and nothing after.
 * 3. After each frame, the next is taken off the receiver only once
 *    the page says it took this one: `took` resolving `true`. Taking
 *    it is what gives the far end room for another (see
 *    `../credit.ts`), so at most one frame waits here and one in the
 *    page. `took` resolving `false` is the page gone.
 * 4. `deliver` answers whether the page is still listening. The first
 *    `false` ends the forwarding at once, and so does the page gone:
 *    the receiver is let go of, which sends its cancel where it has
 *    one and its finish had not come (see `../cancel.ts`), and frees
 *    the queue nobody reads. Nothing further is delivered, the end
 *    included.
 *
 * The receiver decides and not this function: it closes for exactly
 * the reasons the page's own socket client closes its receivers, so
 * delivering its closure is delivering the same fact the page would
 * have had over a socket.
 */
export async function forward(receiver: Receiver<Uint8Array>, deliver: (frame: Uint8Array | undefined) => boolean, took: () => Promise<boolean>): Promise<void> {
  for (;;) {
    const frame = await receiver.next();
    if (frame === undefined) {
      deliver(undefined);
      return;
    }
    if (!deliver(frame) || !(await took())) {
      receiver.letGo();
      return;
    }
  }
}
