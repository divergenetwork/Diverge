// What a client's request frame carries for a volume write.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Reader, Writer } from "../../../../postcard.js";

/**
 * Write one file into a volume: the provider asks for the content on a channel of its own, puts the file in place whole, and says so.
 *
 * On the wire, the tag, then the members as postcard, in this order.
 */
export const Frame = z.object({
  /** Which volume, by the name a listing gave it. */
  name: z.string(),
  /** The destination, as path components from the volume's root — each a name; the root is not a file. */
  path: z.array(z.string()),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 6;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writer.string(frame.name);
  writer.seq(frame.path, (w, name) => w.string(name));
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
  const path = reader.seq((r) => r.string());
  return { name, path };
}
