// What a client's request frame carries for a capacity request.

import { DecodeError, splitTag } from "../../../../../wire/decode.js";

/**
 * Ask a provider how much the caller may still use. Carries nothing: the tag is the
 * whole request, the one byte every scope-opening request spends to
 * name itself, which is what makes an empty payload a REQUEST rather
 * than an empty payload.
 */
export type Frame = Record<string, never>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 23;

/** One byte, and no serialization: there is nothing to serialize. */
export function encode(_frame: Frame = {}): Uint8Array {
  return Uint8Array.of(TAG);
}

/**
 * The request out of its payload. No bytes at all is the `empty`
 * error, a tag naming another request `unexpected_tag`; anything
 * after the tag is ignored rather than refused, since nothing defined
 * follows it and bytes that do mean a peer knows something this
 * version does not.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return {};
}
