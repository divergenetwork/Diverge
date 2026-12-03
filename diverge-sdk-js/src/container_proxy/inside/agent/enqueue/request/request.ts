// What the program's queue is asked to take.

import { z } from "zod";
import { Message } from "../../../../../shared/containers/enqueue/request/message.js";

/**
 * Take these messages onto the queue.
 *
 * The messages are the proxy's whole queue as it sends it — one or
 * more, in the order their batches carried them, each under the key
 * its enqueue carried. The program takes them, with anything else
 * waiting, as one user turn at its next seam: the content of every
 * message, in order, and the user parts of each under its own key, so
 * every sender is still credited in the log. A program that cannot
 * take a block answers a `4xx` before accepting any — the batch
 * refused whole, in its own words — and the proxy answers every
 * message in it with them.
 */
export const Request = z.object({
  /**
   * What the queue takes, in order: every batch the proxy holds, in
   * the order the batches reached it, each batch's messages in the
   * batch's own order.
   */
  messages: z.array(Message),
});
export type Request = z.infer<typeof Request>;
