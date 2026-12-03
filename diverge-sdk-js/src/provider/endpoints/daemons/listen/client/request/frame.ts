// What a client's request frame carries for a listen.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";

/**
 * Listen for the messages sent to the caller's identity, and keep
 * listening. Carries nothing: the tag is the whole request, since
 * what is listened for is the connection's own identity's
 * messages.
 */
export const Frame = z.object({});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 27;

/** One byte: the tag. */
export function encode(_frame: Frame = {}): Uint8Array {
  return Uint8Array.of(TAG);
}

/** The request out of its payload: the tag, and anything after it ignored. */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return {};
}
