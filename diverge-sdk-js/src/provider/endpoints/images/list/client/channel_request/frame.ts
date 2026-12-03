// What a client's channel request frame carries for an image listing.

import { DecodeError } from "../../../../../../wire/decode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * What a caller asks a provider for while a listing is open: the one
 * thing, that it is done.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `cancel` |
 *
 * `cancel` carries nothing and is the scope's cancel (see
 * `wire/cancel.ts`): it needs no room, the provider acts on it where
 * it arrives, this channel is answered with a bare finish, and the
 * scope's finish follows. The listing has no end of its own, so
 * this, the caller's connection ending, and the provider's error are
 * the only ends it has.
 */
export type Frame = "cancel";

/** Tag for `cancel`. */
const CANCEL = 0;

/** What the request says of cancels: `cancel` ends its scope, and none of its channels is cancelled apart from it. */
export const CANCELS: Cancels = scope(CANCEL);

/** One byte. */
export function encode(_frame: Frame): Uint8Array {
  return Uint8Array.of(CANCEL);
}

/** The tag read; what follows it ignored. */
export function decode(bytes: Uint8Array): Frame {
  const tag = bytes[0];
  if (tag === undefined) {
    throw new DecodeError("empty");
  }
  if (tag !== CANCEL) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return "cancel";
}
