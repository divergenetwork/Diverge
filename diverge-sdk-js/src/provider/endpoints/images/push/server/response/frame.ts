// What a server's response frame carries for an image push.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import { Blob, readBlob, writeBlob } from "./blob.js";
import { Exists, readExists, writeExists } from "./exists.js";
import { Pushed, readPushed, writePushed } from "./pushed.js";

/**
 * A blob pulled; the image pushed; the word that the caller owns it
 * already; a refusal; or the news that the provider could not push
 * it. Zero or more `blob` frames, then exactly one of the rest, then
 * the finish. A payload leads with one byte saying which — `0`
 * `blob`, `1` `pushed`, `2` `exists`, `3` `insufficient_capacity`, `4`
 * `unavailable`, `5` `proof_failed`, `6` `malformed`, `7`
 * `unsupported`, `8` `error`, `9` `platform_not_found` — and the rest
 * is the postcard, the error's JSON, or nothing. The refusals are
 * answers, not errors: each says what a caller does next.
 */
export const Frame = z.union([
  /** A blob pulled from the caller and verified. Tag `0`. */
  z.strictObject({ blob: Blob }),
  /** The image is in the caller's Store. Tag `1`. */
  z.strictObject({ pushed: Pushed }),
  /** The caller already owns the digest and holds every platform named, and nothing moved. Tag `2`. */
  z.strictObject({ exists: Exists }),
  /** The Store has no room for the image, by the sizes its manifest declares. Tag `3`. */
  z.literal("insufficient_capacity"),
  /** No registry the provider uses serves the image, and the caller did not supply all of it. Tag `4`. */
  z.literal("unavailable"),
  /** The caller supplied the image and did not prove it holds it; what the attempt brought in is removed. Tag `5`. */
  z.literal("proof_failed"),
  /** A manifest that does not parse, a media type the provider does not take, or a size or a digest that does not match. Tag `6`. */
  z.literal("malformed"),
  /** The provider has no Store, and nothing moved. Tag `7`. */
  z.literal("unsupported"),
  /** A failure. Tag `8`. */
  z.strictObject({ error: Error }),
  /** A platform the request names is not in the image; nothing is added. Tag `9`. */
  z.literal("platform_not_found"),
]);
export type Frame = z.infer<typeof Frame>;

const BLOB = 0;
const PUSHED = 1;
const EXISTS = 2;
const INSUFFICIENT_CAPACITY = 3;
const UNAVAILABLE = 4;
const PROOF_FAILED = 5;
const MALFORMED = 6;
const UNSUPPORTED = 7;
const ERROR = 8;
const PLATFORM_NOT_FOUND = 9;

const BARE = {
  insufficient_capacity: INSUFFICIENT_CAPACITY,
  unavailable: UNAVAILABLE,
  proof_failed: PROOF_FAILED,
  malformed: MALFORMED,
  unsupported: UNSUPPORTED,
  platform_not_found: PLATFORM_NOT_FOUND,
} as const;

/** The tag, then the postcard, the error's JSON, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (typeof frame === "string") {
    return Uint8Array.of(BARE[frame]);
  }
  if ("blob" in frame) {
    return tagged(BLOB, postcard(frame.blob, writeBlob));
  }
  if ("pushed" in frame) {
    return tagged(PUSHED, postcard(frame.pushed, writePushed));
  }
  if ("exists" in frame) {
    return tagged(EXISTS, postcard(frame.exists, writeExists));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case BLOB:
      return { blob: body(rest, readBlob) };
    case PUSHED:
      return { pushed: body(rest, readPushed) };
    case EXISTS:
      return { exists: body(rest, readExists) };
    case INSUFFICIENT_CAPACITY:
      return "insufficient_capacity";
    case UNAVAILABLE:
      return "unavailable";
    case PROOF_FAILED:
      return "proof_failed";
    case MALFORMED:
      return "malformed";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    case PLATFORM_NOT_FOUND:
      return "platform_not_found";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
