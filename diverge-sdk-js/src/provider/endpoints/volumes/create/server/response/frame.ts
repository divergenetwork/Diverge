// What a server's response frame carries for a volume create.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * A creation's answer. One of these on channel `0`, then the scope finishes.
 *
 * On the wire one tag byte, then the variant's own bytes — postcard
 * for a record or a number, JSON for a refusal or the error, nothing
 * for the rest; as JSON, the externally tagged snake-case union.
 */
export const Frame = z.union([
  /** The volume exists. Tag `0`. */
  z.literal("created"),
  /** The provider cannot reserve that many bytes, and nothing exists. Tag `1`. */
  z.literal("insufficient_capacity"),
  /** The provider creates no volume of the mode asked for — the mode is not among its capabilities — and nothing exists. Tag `2`. */
  z.literal("mode_unsupported"),
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `3`. */
  z.literal("unsupported"),
  /** A failure. Tag `4`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const CREATED = 0;
const INSUFFICIENT_CAPACITY = 1;
const MODE_UNSUPPORTED = 2;
const UNSUPPORTED = 3;
const ERROR = 4;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "created") {
    return Uint8Array.of(CREATED);
  }
  if (frame === "insufficient_capacity") {
    return Uint8Array.of(INSUFFICIENT_CAPACITY);
  }
  if (frame === "mode_unsupported") {
    return Uint8Array.of(MODE_UNSUPPORTED);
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
    case CREATED:
      return "created";
    case INSUFFICIENT_CAPACITY:
      return "insufficient_capacity";
    case MODE_UNSUPPORTED:
      return "mode_unsupported";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
