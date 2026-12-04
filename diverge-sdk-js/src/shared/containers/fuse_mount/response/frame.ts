// Whether a FUSE mount made while a container runs is made.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../wire/decode.js";
import { json, tagged } from "../../../../wire/encode.js";
import { Error } from "../../../error.js";

/**
 * Whether the mount the caller asked for while the container runs is
 * made. A payload leads with one byte saying which — `0` `mounted`,
 * `1` `overlaps`, `2` `taken`, `3` `error` — and only the error carries
 * anything after it. Exactly one, then the finish; a `mounted` precedes
 * every ask the provider relays for the mount's id. As JSON, the
 * variant snake case, the error over its payload.
 */
export const Frame = z.union([
  /** The mount is made and serving at the path; every ask of the id follows. Tag `0`. */
  z.literal("mounted"),
  /** The path is a mount's the container holds, lies inside one, or holds one; nothing is mounted. Tag `1`. */
  z.literal("overlaps"),
  /** The id is one the container holds a FUSE mount under; nothing is mounted. Tag `2`. */
  z.literal("taken"),
  /** The proxy did not make the mount: its error, verbatim. Tag `3`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

/** Tag for `mounted`. */
export const MOUNTED = 0;
/** Tag for `overlaps`. */
export const OVERLAPS = 1;
/** Tag for `taken`. */
export const TAKEN = 2;
/** Tag for `error`. */
export const ERROR = 3;

/** A tag, and — for the error alone — its JSON. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "mounted":
      return tagged(MOUNTED);
    case "overlaps":
      return tagged(OVERLAPS);
    case "taken":
      return tagged(TAKEN);
    default:
      return tagged(ERROR, json(Error, frame.error));
  }
}

/** A frame out of its payload. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case MOUNTED:
      return "mounted";
    case OVERLAPS:
      return "overlaps";
    case TAKEN:
      return "taken";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
