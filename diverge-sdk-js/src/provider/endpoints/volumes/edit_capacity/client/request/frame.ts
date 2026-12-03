// What a client's request frame carries for a volume edit capacity.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Reader, Writer } from "../../../../postcard.js";

/**
 * Ask how far one volume may grow: the largest size an edit of it could be given, as of now.
 *
 * On the wire, the tag, then the members as postcard, in this order.
 */
export const Frame = z.object({
  /** Which volume, by the name a listing gave it. */
  name: z.string(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 11;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writer.string(frame.name);
  return writer.finish();
}

/**
 * The request out of its payload: the tag, then the postcard body.
 * Bytes after the body are ignored, as postcard's `from_bytes` does.
 */
export function decode(payload: Uint8Array): Frame {
  const [tag, rest] = splitTag(payload);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  const reader = new Reader(rest);
  const name = reader.string();
  return { name };
}
