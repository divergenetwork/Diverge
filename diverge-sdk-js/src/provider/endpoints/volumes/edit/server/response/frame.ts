// What a server's response frame carries for a volume edit.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * An edit's answer. One of these on channel `0`, then the scope finishes.
 *
 * On the wire one tag byte, then the variant's own bytes — postcard
 * for a record or a number, JSON for a refusal or the error, nothing
 * for the rest; as JSON, the externally tagged snake-case union.
 */
export const Frame = z.union([
  /** The size, and the mode, are what was asked for. Tag `0`. */
  z.literal("edited"),
  /** The provider cannot reserve that many bytes, and the volume is as it was. Tag `1`. */
  z.literal("insufficient_capacity"),
  /** The volume holds more than the size asked for, so it cannot be shrunk to it; the volume is as it was. Tag `2`. */
  z.literal("content_too_large"),
  /** The mode asked for is not among the provider's capabilities; the volume is as it was. Tag `3`. */
  z.literal("mode_unsupported"),
  /** The volume is mounted in a running container, and was not edited. Tag `4`. */
  z.literal("mounted"),
  /** A FUSE serve holds the volume, and it was not edited. Tag `5`. */
  z.literal("fuse_served"),
  /** Another operation — a stat, a read, a write, a filetree, an edit, a delete — has the volume to itself, and it was not edited. Tag `6`. */
  z.literal("held"),
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `7`. */
  z.literal("unsupported"),
  /** A failure. Tag `8`. */
  z.strictObject({ error: Error }),
  /** The volume is one the provider provides as it is — its listing says `provided` — and it was not edited. Tag `9`. */
  z.literal("provided"),
]);
export type Frame = z.infer<typeof Frame>;

const EDITED = 0;
const INSUFFICIENT_CAPACITY = 1;
const CONTENT_TOO_LARGE = 2;
const MODE_UNSUPPORTED = 3;
const MOUNTED = 4;
const FUSE_SERVED = 5;
const HELD = 6;
const UNSUPPORTED = 7;
const ERROR = 8;
const PROVIDED = 9;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "edited") {
    return Uint8Array.of(EDITED);
  }
  if (frame === "insufficient_capacity") {
    return Uint8Array.of(INSUFFICIENT_CAPACITY);
  }
  if (frame === "content_too_large") {
    return Uint8Array.of(CONTENT_TOO_LARGE);
  }
  if (frame === "mode_unsupported") {
    return Uint8Array.of(MODE_UNSUPPORTED);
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
  if (frame === "provided") {
    return Uint8Array.of(PROVIDED);
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes, parsed as the tag promised. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case EDITED:
      return "edited";
    case INSUFFICIENT_CAPACITY:
      return "insufficient_capacity";
    case CONTENT_TOO_LARGE:
      return "content_too_large";
    case MODE_UNSUPPORTED:
      return "mode_unsupported";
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
    case PROVIDED:
      return "provided";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
