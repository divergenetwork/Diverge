// What a server's response frame carries for a volume create capacity.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { Reader, Writer } from "../../../../postcard.js";

/**
 * How large a volume may be made, or why not. One of these on channel `0`, then the scope finishes.
 *
 * On the wire one tag byte, then the variant's own bytes — postcard
 * for a record or a number, JSON for a refusal or the error, nothing
 * for the rest; as JSON, the externally tagged snake-case union.
 */
export const Frame = z.union([
  /** The number of bytes, as of now: a postcard varint. Tag `0`. */
  z.strictObject({ capacity: z.number().int().nonnegative() }),
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `1`. */
  z.literal("unsupported"),
  /** A failure. Tag `2`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const CAPACITY = 0;
const UNSUPPORTED = 1;
const ERROR = 2;

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "unsupported") {
    return Uint8Array.of(UNSUPPORTED);
  }
  if ("capacity" in frame) {
    return new Writer().u8(CAPACITY).varint(frame.capacity).finish();
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes, parsed as the tag promised. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case CAPACITY:
      return { capacity: new Reader(rest).varint() };
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
