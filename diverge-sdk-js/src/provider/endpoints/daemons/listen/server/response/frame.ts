// What a server's response frame carries for a listen.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import type { Identity } from "../../../../../../shared/identity.js";
import { Reader, Writer } from "../../../../postcard.js";
import { identityLength, readIdentity, writeIdentity } from "../../../postcard.js";
import { Message } from "./message.js";

/**
 * A message sent to the caller, or the refusal of the listen. A
 * listen is a stream kept open. A payload leads with one byte saying
 * which, and the rest is that variant's own bytes. The rules:
 *
 * 1. **The messages.** Zero or more `message`s, one per message sent
 *    to the caller's identity while the scope is open, in the order
 *    the provider queued them.
 * 2. **One ahead.** The provider sends a message only once the caller
 *    has taken the one before it, and answers that message's sender
 *    delivered then.
 * 3. **No end of its own.** The finish follows the caller's cancel or
 *    the caller's connection ending, and nothing else.
 * 4. **The refusals.** A provider that relays no messages sends
 *    `unsupported` first and alone; a connection with a listen open
 *    already, or an identity with a listen open on another
 *    connection, is sent `already_open` first and alone; the finish
 *    follows either.
 * 5. **No error.** A provider always knows who is listening.
 * 6. **Any connected identity.** Listening does not require being
 *    listed.
 */
export const Frame = z.union([
  /**
   * A message sent to the caller. Tag `0`: the sender's identity as
   * postcard, then the body, running to the end of the payload.
   */
  z.strictObject({ message: Message }),
  /** The provider relays no messages. Tag `1`. */
  z.literal("unsupported"),
  /** Refused: a listen is open on this connection already, or under the caller's identity on another. Tag `2`. */
  z.literal("already_open"),
]);
export type Frame = z.infer<typeof Frame>;

const MESSAGE = 0;
const UNSUPPORTED = 1;
const ALREADY_OPEN = 2;

/** A message's payload from its parts, as `encode` writes a `message`. */
export function encodeMessage(from: Identity, body: Uint8Array): Uint8Array {
  const writer = new Writer().u8(MESSAGE);
  writeIdentity(writer, from);
  return writer.raw(body).finish();
}

/** The tag, then the sender's identity as postcard and the body as it is; the refusals are their tag alone. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "unsupported") {
    return tagged(UNSUPPORTED);
  }
  if (frame === "already_open") {
    return tagged(ALREADY_OPEN);
  }
  return encodeMessage(frame.message.from, frame.message.body);
}

/** A frame out of its payload. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case MESSAGE: {
      const from = readIdentity(new Reader(rest));
      return { message: { from, body: rest.slice(identityLength(from)) } };
    }
    case UNSUPPORTED:
      return "unsupported";
    case ALREADY_OPEN:
      return "already_open";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
