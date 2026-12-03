// What a client's request frame carries for a volume create-capacity
// question.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";

/**
 * Ask how large a volume may be made: the largest size a create could
 * be given, as of now. Carries nothing: the tag is the whole request.
 * In its JSON form, `null`.
 */
export const Frame = z.null();
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 9;

/** One byte, and nothing to serialize. */
export function encode(_frame: Frame = null): Uint8Array {
  return Uint8Array.of(TAG);
}

/** The request out of its payload: the tag, and anything after it ignored. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return null;
}
