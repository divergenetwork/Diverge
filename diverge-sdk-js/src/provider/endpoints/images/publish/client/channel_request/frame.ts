// What a client's channel request frame carries on a publish scope.

import { DecodeError } from "../../../../../../wire/decode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * What a client asks the provider for while a publish is under way.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `cancel` |
 *
 * `cancel` carries nothing and is the scope's cancel (see
 * `wire/cancel.ts`): it needs no room and never waits; the provider
 * stops the publish where it arrives and sends nothing more in the scope
 * but this channel's bare finish and the scope's finish; a cancel of
 * a scope that has finished changes nothing; and a client that lets
 * go of the scope's answer before its finish sends it by itself.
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

/** The tag read; anything after it is ignored rather than refused. */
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
