// One message, as its receiver reads it.

import { z } from "zod";
import { Identity } from "../../../../../../shared/identity.js";

/**
 * One message sent to the caller: who sent it, and its bytes. The
 * sender is the identity the provider authorized its connection
 * under; the body is the sender's own, unread by anything between.
 */
export const Message = z.object({
  /** The sender, as the provider knows it. */
  from: Identity,
  /** The message's bytes, as the sender wrote them. */
  body: z.custom<Uint8Array>((value) => value instanceof Uint8Array),
});
export type Message = z.infer<typeof Message>;
