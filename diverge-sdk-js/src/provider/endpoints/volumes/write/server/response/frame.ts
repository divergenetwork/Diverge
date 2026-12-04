// What a server's response frame carries for a volume write.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * A write's answer: the file landed, or why not. One of these on channel `0`, then the scope finishes.
 *
 * On the wire one tag byte, then the variant's own bytes — postcard
 * for a record or a number, JSON for a refusal or the error, nothing
 * for the rest; as JSON, the externally tagged snake-case union.
 */
export const Frame = z.union([
  /** The file landed, whole. Tag `0`. */
  z.literal("written"),
  /** The volume is mounted in a running container, and was not written. Tag `1`. */
  z.literal("mounted"),
  /** A FUSE serve holds the volume, and it was not written. Tag `2`. */
  z.literal("fuse_served"),
  /** Another operation — a stat, a read, a write, a filetree, an edit, a delete — has the volume to itself, and it was not written. Tag `3`. */
  z.literal("held"),
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `4`. */
  z.literal("unsupported"),
  /** A failure. Tag `5`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const WRITTEN = 0;
const MOUNTED = 1;
const FUSE_SERVED = 2;
const HELD = 3;
const UNSUPPORTED = 4;
const ERROR = 5;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "written") {
    return Uint8Array.of(WRITTEN);
  }
  if (frame === "mounted") {
    return Uint8Array.of(MOUNTED);
  }
  if (frame === "fuse_served") {
    return Uint8Array.of(FUSE_SERVED);
  }
  if (frame === "held") {
    return Uint8Array.of(HELD);
  }
  if (frame === "unsupported") {
    return Uint8Array.of(UNSUPPORTED);
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes, parsed as the tag promised. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case WRITTEN:
      return "written";
    case MOUNTED:
      return "mounted";
    case FUSE_SERVED:
      return "fuse_served";
    case HELD:
      return "held";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
