// What a client's request frame carries for a expose url.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";

/**
 * Ask the provider for the base URL of the caller's identity.
 * Carries nothing: the identity is the connection's, which the
 * provider knows and the connector does not choose, so there is
 * nothing to say beyond the asking.
 */
export const Frame = z.object({});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 30;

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
