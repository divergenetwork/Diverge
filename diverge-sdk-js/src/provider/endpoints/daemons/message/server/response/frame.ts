// What a server's response frame carries for a message.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Reader, Writer } from "../../../../postcard.js";

/**
 * A message's one answer: exactly one per scope, before the finish
 * that ends it, or none at all — but it comes when the fate is known,
 * which may be long after the ask, since a message waits in its
 * receiver's queue and nothing times it out. A payload leads with
 * one byte saying which, and only `rate_limited` carries anything
 * after it. The rules:
 *
 * 1. **Received is taken.** `delivered` is sent once the receiver's
 *    reader has taken the message off its queue.
 * 2. **Nothing kept.** A receiver with no listen scope open is
 *    `not_listening` at once, and so is one whose listen scope ends
 *    before it took the message.
 * 3. **The cancel.** The caller's cancel ends the scope where it
 *    arrives; a message still queued is taken out. Nothing more is
 *    sent but the finishes, and nothing says which it was.
 * 4. **The rate.** A send over its identity's window is
 *    `rate_limited`, and nothing is queued.
 * 5. **The refusals.** `not_listening`, `rate_limited`, `unsupported`
 *    and `already_open` are each sent before anything is queued.
 * 6. **No error.** A provider always knows who is listening.
 * 7. **Any connected identity.** Sending requires neither being
 *    listed nor listening.
 *
 * A scope that finishes with no response before it was cancelled, or
 * not served, and says nothing of whether the receiver took it.
 */
export const Frame = z.union([
  /** The receiver's reader took the message. Tag `0`. */
  z.literal("delivered"),
  /** The receiver is not listening, or stopped before it took the message. Tag `1`. */
  z.literal("not_listening"),
  /** The sender is over its window, and nothing was queued. Tag `2`, then `retry_after`, a `u32` as a postcard varint. */
  z.strictObject({
    rate_limited: z.strictObject({
      /** The seconds until the window ends, rounded up. */
      retry_after: z.number().int().min(0).max(0xffffffff),
    }),
  }),
  /** The provider relays no messages. Tag `3`. */
  z.literal("unsupported"),
  /** Refused: this connection has a message open already. Tag `4`. */
  z.literal("already_open"),
]);
export type Frame = z.infer<typeof Frame>;

const DELIVERED = 0;
const NOT_LISTENING = 1;
const RATE_LIMITED = 2;
const UNSUPPORTED = 3;
const ALREADY_OPEN = 4;

/** The tag, and `rate_limited`'s varint after it. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "delivered":
      return tagged(DELIVERED);
    case "not_listening":
      return tagged(NOT_LISTENING);
    case "unsupported":
      return tagged(UNSUPPORTED);
    case "already_open":
      return tagged(ALREADY_OPEN);
    default:
      return tagged(RATE_LIMITED, new Writer().varint(frame.rate_limited.retry_after).finish());
  }
}

/** A frame out of its payload. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DELIVERED:
      return "delivered";
    case NOT_LISTENING:
      return "not_listening";
    case RATE_LIMITED: {
      const retry_after = new Reader(rest).varint();
      if (retry_after > 0xffffffff) {
        throw new DecodeError("body");
      }
      return { rate_limited: { retry_after } };
    }
    case UNSUPPORTED:
      return "unsupported";
    case ALREADY_OPEN:
      return "already_open";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
