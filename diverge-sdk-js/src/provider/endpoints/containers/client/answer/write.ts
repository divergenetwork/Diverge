// The content of a write this end started, when the provider asks
// for it.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { Encoders } from "../encoders.js";
import type { Writes } from "../writes.js";
import { finish, pieces, respond, respondPieces } from "./send.js";

/** A thrown value's words. */
function message(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/**
 * The pending content under `writeId` as `body` frames of at most
 * the chunk size, then the finish; an `error` frame, then the
 * finish, for content that failed part-way or an id nothing was
 * started under.
 */
export async function write(handle: Handle, scope: number, channel: number, writeId: number, writes: Writes, encoders: Encoders): Promise<void> {
  const content = writes.take(writeId);
  if (content === undefined) {
    const bytes = encoders.write_error(`no write ${writeId} is pending`);
    if (bytes !== undefined) {
      await respond(handle, scope, channel, bytes);
    }
    return await finish(handle, scope, channel);
  }
  const iterator = pieces(content)[Symbol.asyncIterator]();
  for (;;) {
    let next;
    try {
      next = await iterator.next();
    } catch (error) {
      const bytes = encoders.write_error(message(error));
      if (bytes !== undefined) {
        await respond(handle, scope, channel, bytes);
      }
      break;
    }
    if (next.done === true) {
      break;
    }
    try {
      await respondPieces(handle, scope, channel, next.value, encoders.write_body);
    } catch (error) {
      // Read no further: the source is let go of.
      await iterator.return?.(undefined);
      throw error;
    }
  }
  await finish(handle, scope, channel);
}
