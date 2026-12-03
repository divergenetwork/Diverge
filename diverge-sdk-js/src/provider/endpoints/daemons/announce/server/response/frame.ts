// What a server's response frame carries for an announce.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";

/**
 * The refusal of an announce. An announce is a scope kept open, and
 * an announce that stands is answered by nothing. The rules:
 *
 * 1. **No response while it stands.** The scope is open, and that is
 *    the whole answer.
 * 2. **Listed while open.** While the scope is open, the caller's
 *    identity is in the provider's `daemons.list`, with the request's
 *    announcement.
 * 3. **The end.** The scope ends on the caller's cancel, or on the
 *    caller's connection ending; the caller then leaves the listing,
 *    and after a cancel the finish follows.
 * 4. **One per connection.** A connection with an announce open
 *    already is sent `already_open` first and alone, and the finish
 *    follows it.
 * 5. **The capability.** A provider that does not state `discovery`
 *    sends `unsupported` first and alone, and the finish follows it.
 */
export const Frame = z.union([
  /** Refused: this connection has an announce open already. Tag `0`. */
  z.literal("already_open"),
  /** Refused: the provider does not state the `discovery` capability. Tag `1`. */
  z.literal("unsupported"),
]);
export type Frame = z.infer<typeof Frame>;

const ALREADY_OPEN = 0;
const UNSUPPORTED = 1;

/** The tag alone. */
export function encode(frame: Frame): Uint8Array {
  return tagged(frame === "already_open" ? ALREADY_OPEN : UNSUPPORTED);
}

/** A frame out of its payload. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  switch (tag) {
    case ALREADY_OPEN:
      return "already_open";
    case UNSUPPORTED:
      return "unsupported";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
