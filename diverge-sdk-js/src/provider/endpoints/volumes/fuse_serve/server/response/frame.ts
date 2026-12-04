// What a server's response frame carries for a volume fuse serve.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { VolumeMode } from "../../../../../../shared/containers/response/volume_mode.js";

/**
 * A FUSE serve's first answer: serving, or why not. One of these on channel `0`, then the scope finishes.
 *
 * On the wire one tag byte, then the variant's own bytes — postcard
 * for a record or a number, JSON for a refusal or the error, nothing
 * for the rest; as JSON, the externally tagged snake-case union.
 */
export const Frame = z.union([
  /** The volume is held, and asks may be opened. Tag `0`. */
  z.literal("serving"),
  /** A running container has the volume, and the provider does not FUSE serve a volume of its mode beside one. Tag `1`. */
  z.literal("mounted"),
  /** Another FUSE serve holds the volume, and the provider FUSE serves a volume of its mode once. Tag `2`. */
  z.literal("fuse_served"),
  /** Another operation — a stat, a read, a write, a filetree, an edit, a delete — has the volume to itself, and it was not served. Tag `3`. */
  z.literal("held"),
  /** The volume is not in the mode the request means it to have: its name and the mode it is in, as JSON. Tag `4`. */
  z.strictObject({ volume_mode: VolumeMode }),
  /** The provider does not FUSE serve a volume of the mode the volume is in. Tag `5`. */
  z.literal("unsupported"),
  /** A failure. Tag `6`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const SERVING = 0;
const MOUNTED = 1;
const FUSE_SERVED = 2;
const HELD = 3;
const VOLUME_MODE = 4;
const UNSUPPORTED = 5;
const ERROR = 6;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "serving") {
    return Uint8Array.of(SERVING);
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
  if ("volume_mode" in frame) {
    return tagged(VOLUME_MODE, json(VolumeMode, frame.volume_mode));
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes, parsed as the tag promised. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case SERVING:
      return "serving";
    case MOUNTED:
      return "mounted";
    case FUSE_SERVED:
      return "fuse_served";
    case HELD:
      return "held";
    case VOLUME_MODE:
      return { volume_mode: VolumeMode.parse(jsonOf(rest)) };
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
