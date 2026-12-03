// What a client's request frame carries for a volume fuse serve.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Reader, Writer } from "../../../../postcard.js";
import { Mode, readMode, writeMode } from "../../../mode.js";

/**
 * Serve a volume: hold it, and answer the FUSE asks the caller opens on the scope from it, until the caller's cancel.
 *
 * On the wire, the tag, then the members as postcard, in this order.
 */
export const Frame = z.object({
  /** Which volume, by the name a listing gave it. */
  name: z.string(),
  /** The mode the FUSE serve means the volume to have: `persistent`, `ephemeral` or `read_only`; a volume in another mode refuses it. */
  mode: Mode,
  /** The most bytes this FUSE serve's own layer may hold, for an ephemeral volume; read only where the mode is `ephemeral`. */
  overlay_disk: z.number().int().nonnegative(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 8;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writer.string(frame.name);
  writeMode(writer, frame.mode);
  writer.varint(frame.overlay_disk);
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
  const mode = readMode(reader);
  const overlay_disk = reader.varint();
  return { name, mode, overlay_disk };
}
