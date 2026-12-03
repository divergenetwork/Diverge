// What a client's request frame carries for a volume edit.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Reader, Writer } from "../../../../postcard.js";
import { Change, readChange, writeChange } from "./change.js";

/**
 * Change a volume's reserved size, its mode, or both.
 *
 * On the wire, the tag, then the members as postcard, in this order.
 */
export const Frame = z.object({
  /** Which volume, by the name a listing gave it. */
  name: z.string(),
  /** What to change: the size, the mode, or both. See `Change`. */
  change: Change,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 12;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writer.string(frame.name);
  writeChange(writer, frame.change);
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
  const change = readChange(reader);
  return { name, change };
}
