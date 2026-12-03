// What a client's request frame carries for a volume create.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Reader, Writer } from "../../../../postcard.js";
import { Mode, readMode, writeMode } from "../../../mode.js";

/**
 * Make a volume under a name, of a size and in a mode.
 *
 * On the wire, the tag, then the members as postcard, in this order.
 */
export const Frame = z.object({
  /** What to call it. */
  name: z.string(),
  /** How big it is, in BYTES. */
  bytes: z.number().int().nonnegative(),
  /** The mode the volume starts in: persistent, ephemeral, or read only. */
  mode: Mode,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 10;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writer.string(frame.name);
  writer.varint(frame.bytes);
  writeMode(writer, frame.mode);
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
  const bytes = reader.varint();
  const mode = readMode(reader);
  return { name, bytes, mode };
}
