// One message of a batch.

import { z } from "zod";
import { ContentBlockSchema } from "@modelcontextprotocol/core";

/**
 * One message: the key and the content. An enqueue's `Request` carries
 * these, in order, and so do the two calls the proxy makes of them
 * inside the container — a `run` and an `enqueue` — so the message is
 * one type from the caller to the agent's program.
 */
export const Message = z.object({
  /**
   * The caller's handle on the message: what each of its user parts
   * carries back, so the log credits its sender. Not unique, and not
   * read by the provider or the proxy, which carry it and nothing else.
   */
  key: z.string(),
  /** The message's content, in order. */
  content: z.array(ContentBlockSchema),
});
export type Message = z.infer<typeof Message>;
