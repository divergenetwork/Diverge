// What a client's channel request frame carries on a write scope.

import { scope, type Cancels } from "../../../../../../../wire/cancel.js";
import { DecodeError, splitTag } from "../../../../../../../wire/decode.js";
import { tagged } from "../../../../../../../wire/encode.js";

/**
 * What a client asks the proxy for while a write is under way. A
 * payload leads with one byte saying which.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `cancel` |
 *
 * `cancel` stops the write. It carries nothing, and is the scope's
 * cancel, as `wire/cancel.ts` states one:
 *
 * 1. It needs no room, and never waits.
 * 2. The proxy acts on it where it arrives: it stops the write, and
 *    sends nothing more in the scope but this channel's finish, bare,
 *    and the scope's finish. Frames it had already sent precede them,
 *    since a cancel is a request and not a recall.
 * 3. A cancel of a scope that has finished changes nothing; a second
 *    cancel changes nothing either.
 * 4. A client that lets go of the scope's answer before its finish
 *    sends it by itself.
 */
export type Frame = "cancel";

const CANCEL = 0;

/** What the request says of cancels: `cancel` ends its scope, and none of its channels is cancelled apart from it. */
export const CANCELS: Cancels = scope(CANCEL);

/** One byte. */
export function encode(_frame: Frame): Uint8Array {
  return tagged(CANCEL);
}

/** The ask out of its payload; anything after the tag is ignored rather than refused. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== CANCEL) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return "cancel";
}
