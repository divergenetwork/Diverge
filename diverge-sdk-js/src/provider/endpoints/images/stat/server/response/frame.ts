// What a server's response frame carries for an image stat.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import { Stat, readStat, writeStat } from "./stat.js";

/**
 * The image examined, or the news that it could not be. One of these
 * on channel `0`, then the scope finishes. A payload leads with one
 * byte saying which — `0` `stat`, `1` `unsupported`, `2` `error` —
 * and the rest is the stat's postcard, nothing, or the error's JSON.
 */
export const Frame = z.union([
  /** The image examined. Tag `0`. */
  z.strictObject({ stat: Stat }),
  /** The provider has no Store, and nothing was done. Tag `1`. */
  z.literal("unsupported"),
  /** A failure: a digest the caller owns no image by is one, and so is a provider that could not look. Tag `2`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const STAT = 0;
const UNSUPPORTED = 1;
const ERROR = 2;

/** The tag, then the stat's postcard, nothing, or the error's JSON. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "unsupported") {
    return Uint8Array.of(UNSUPPORTED);
  }
  if ("stat" in frame) {
    return tagged(STAT, postcard(frame.stat, writeStat));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case STAT:
      return { stat: body(rest, readStat) };
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
