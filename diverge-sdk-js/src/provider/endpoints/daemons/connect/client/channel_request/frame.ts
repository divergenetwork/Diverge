// What a client's channel request frame carries on a daemons connect scope.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * What a client asks the provider for while a daemons connect is open:
 * one thing, `cancel`, tag `0`, carrying nothing. It needs no room;
 * the provider acts on it where it arrives, answers its channel with
 * a bare finish, hangs up the relayed connection and finishes the scope, and what it
 * sent before stands.
 */
export type Frame = "cancel";

/** Tag for `cancel`. */
const CANCEL = 0;

/** What the request says of cancels: `cancel` ends its scope, and none of its channels is cancelled apart from it. */
export const CANCELS: Cancels = scope(CANCEL);

/** One byte: the tag. */
export function encode(_frame: Frame = "cancel"): Uint8Array {
  return Uint8Array.of(CANCEL);
}

/** The frame out of its payload; anything after the tag is ignored. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== CANCEL) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return "cancel";
}
