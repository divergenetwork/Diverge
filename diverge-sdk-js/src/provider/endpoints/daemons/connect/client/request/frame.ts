// What a client's request frame carries for a connect.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Identity } from "../../../../../../shared/identity.js";

/**
 * Ask the provider to connect this daemon to another: the acceptor by
 * the identity the provider authorized its connection under. One JSON
 * object behind the tag.
 */
export const Frame = z.object({
  /** The daemon to reach: the identity it accepts under. */
  daemon: Identity,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 25;

/** The tag, then the frame as JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json({ daemon: { issuer: frame.daemon.issuer, subject: frame.daemon.subject } }));
}

/** The request out of its payload. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return Frame.parse(jsonOf(rest));
}
