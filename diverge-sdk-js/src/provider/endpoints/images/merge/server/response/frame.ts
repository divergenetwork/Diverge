// What a server's response frame carries for an image merge.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import { Merged, readMerged, writeMerged } from "./merged.js";

/**
 * The image merged; the word that the caller owns it already; a
 * refusal; or the news that the provider could not. One of these on
 * channel `0`, then the scope finishes. A payload leads with one byte
 * saying which — `0` `merged`, `1` `exists`, `2` `not_found`, `3`
 * `platform_not_held`, `4` `platform_repeated`, `5`
 * `insufficient_capacity`, `6` `unsupported`, `7` `error` — and the
 * rest is the merged image's or the digest's postcard, the error's
 * JSON, or nothing. The refusals are answers, not errors: each is
 * something a caller acts on.
 */
export const Frame = z.union([
  /** The new image is in the caller's Store. Tag `0`. */
  z.strictObject({ merged: Merged }),
  /** The merge made a digest the caller already owns, and nothing was added: the digest. Tag `1`. */
  z.strictObject({ exists: z.string() }),
  /** The caller owns no image by one of the digests named. Tag `2`. */
  z.literal("not_found"),
  /** A source does not hold a platform the request takes from it. Tag `3`. */
  z.literal("platform_not_held"),
  /** A platform is named more than once across the request. Tag `4`. */
  z.literal("platform_repeated"),
  /** The Store has no room for the image. Tag `5`. */
  z.literal("insufficient_capacity"),
  /** The provider has no Store. Tag `6`. */
  z.literal("unsupported"),
  /** A failure. Tag `7`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const MERGED = 0;
const EXISTS = 1;
const NOT_FOUND = 2;
const PLATFORM_NOT_HELD = 3;
const PLATFORM_REPEATED = 4;
const INSUFFICIENT_CAPACITY = 5;
const UNSUPPORTED = 6;
const ERROR = 7;

const BARE = {
  not_found: NOT_FOUND,
  platform_not_held: PLATFORM_NOT_HELD,
  platform_repeated: PLATFORM_REPEATED,
  insufficient_capacity: INSUFFICIENT_CAPACITY,
  unsupported: UNSUPPORTED,
} as const;

/** The tag, then the postcard, the error's JSON, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (typeof frame === "string") {
    return Uint8Array.of(BARE[frame]);
  }
  if ("merged" in frame) {
    return tagged(MERGED, postcard(frame.merged, writeMerged));
  }
  if ("exists" in frame) {
    return tagged(EXISTS, postcard(frame.exists, (w, digest) => w.string(digest)));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case MERGED:
      return { merged: body(rest, readMerged) };
    case EXISTS:
      return { exists: body(rest, (r) => r.string()) };
    case NOT_FOUND:
      return "not_found";
    case PLATFORM_NOT_HELD:
      return "platform_not_held";
    case PLATFORM_REPEATED:
      return "platform_repeated";
    case INSUFFICIENT_CAPACITY:
      return "insufficient_capacity";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
