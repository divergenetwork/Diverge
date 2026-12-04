// What a server's response frame carries for a volume read.

import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import * as read from "../../../../../../shared/containers/read/response/frame.js";

/**
 * One frame of a volume read: a piece of the file, each appending to
 * the pieces before it, then the finish; or, first and alone, why the
 * file was not read. One tag byte, then the variant's own bytes: the
 * piece raw, the error as JSON, nothing for the rest.
 */
export type Frame =
  /** A piece of the file. Tag `0`. */
  | { readonly body: read.Frame }
  /** The volume is mounted in a running container, and was not read. Tag `1`. */
  | "mounted"
  /** A FUSE serve holds the volume, and it was not read. Tag `2`. */
  | "fuse_served"
  /** Another operation has the volume to itself, and it was not read. Tag `3`. */
  | "held"
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `4`. */
  | "unsupported"
  /** A failure. Tag `5`. */
  | { readonly error: Error };

const BODY = 0;
const MOUNTED = 1;
const FUSE_SERVED = 2;
const HELD = 3;
const UNSUPPORTED = 4;
const ERROR = 5;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "mounted":
      return Uint8Array.of(MOUNTED);
    case "fuse_served":
      return Uint8Array.of(FUSE_SERVED);
    case "held":
      return Uint8Array.of(HELD);
    case "unsupported":
      return Uint8Array.of(UNSUPPORTED);
  }
  if ("body" in frame) {
    return tagged(BODY, read.encode(frame.body));
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case BODY:
      return { body: read.decode(rest) };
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
