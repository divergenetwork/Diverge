// The one channel a client opens on a volume filetree: the cancel.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * What a client asks the provider for while a filetree is open: one
 * thing, `cancel`, tag `0`, carrying nothing. It needs no room and the
 * provider acts on it where it arrives, answering its channel with a
 * bare finish, sending nothing more on the scope but its finish; what
 * was sent before stands.
 */
export type Frame = "cancel";

/** Tag for `cancel`. */
const CANCEL = 0;

/** One byte. */
export function encode(_frame: Frame): Uint8Array {
  return Uint8Array.of(CANCEL);
}

/** A channel request out of its bytes. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== CANCEL) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return "cancel";
}

/**
 * What the request says of cancels (see `wire/cancel.ts`): `cancel`
 * ends its scope, and none of its channels is cancelled apart from it.
 */
export const CANCELS: Cancels = scope(CANCEL);
