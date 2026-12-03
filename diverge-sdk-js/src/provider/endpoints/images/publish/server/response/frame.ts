// What a server's response frame carries for an image publish.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import { Blob, readBlob, writeBlob } from "./blob.js";
import { Published, readPublished, writePublished } from "./published.js";

/**
 * A blob uploaded; the image published; a refusal; or the news that
 * the provider could not. Zero or more `blob` frames, then exactly one
 * of the rest, then the finish. A payload leads with one byte saying
 * which — `0` `blob`, `1` `published`, `2` `not_found`, `3`
 * `incomplete`, `4` `registry_unlisted`, `5` `malformed`, `6`
 * `unauthorized`, `7` `denied`, `8` `unsupported`, `9` `error` — and
 * the rest is the postcard, the error's JSON, or nothing. A publish
 * that ends with any but `published` may have left blobs in the
 * registry; no tag was moved unless the answer is `published`.
 */
export const Frame = z.union([
  /** A blob the registry took from the provider. Tag `0`. */
  z.strictObject({ blob: Blob }),
  /** The registry holds the image, with every tag asked for. Tag `1`. */
  z.strictObject({ published: Published }),
  /** The caller owns no image by the digest, and nothing was sent. Tag `2`. */
  z.literal("not_found"),
  /** The image does not hold every platform its manifest names, and nothing was sent. Tag `3`. */
  z.literal("incomplete"),
  /** The registry named is none of the provider's `images.registries`. Tag `4`. */
  z.literal("registry_unlisted"),
  /** The repository path or a tag is not one. Tag `5`. */
  z.literal("malformed"),
  /** The registry did not take the credential, or wanted one and was given none. Tag `6`. */
  z.literal("unauthorized"),
  /** The registry took the credential, and it may not write to the repository. Tag `7`. */
  z.literal("denied"),
  /** The provider has no Store. Tag `8`. */
  z.literal("unsupported"),
  /** A failure. Tag `9`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const BLOB = 0;
const PUBLISHED = 1;
const NOT_FOUND = 2;
const INCOMPLETE = 3;
const REGISTRY_UNLISTED = 4;
const MALFORMED = 5;
const UNAUTHORIZED = 6;
const DENIED = 7;
const UNSUPPORTED = 8;
const ERROR = 9;

const BARE = {
  not_found: NOT_FOUND,
  incomplete: INCOMPLETE,
  registry_unlisted: REGISTRY_UNLISTED,
  malformed: MALFORMED,
  unauthorized: UNAUTHORIZED,
  denied: DENIED,
  unsupported: UNSUPPORTED,
} as const;

/** The tag, then the postcard, the error's JSON, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (typeof frame === "string") {
    return Uint8Array.of(BARE[frame]);
  }
  if ("blob" in frame) {
    return tagged(BLOB, postcard(frame.blob, writeBlob));
  }
  if ("published" in frame) {
    return tagged(PUBLISHED, postcard(frame.published, writePublished));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case BLOB:
      return { blob: body(rest, readBlob) };
    case PUBLISHED:
      return { published: body(rest, readPublished) };
    case NOT_FOUND:
      return "not_found";
    case INCOMPLETE:
      return "incomplete";
    case REGISTRY_UNLISTED:
      return "registry_unlisted";
    case MALFORMED:
      return "malformed";
    case UNAUTHORIZED:
      return "unauthorized";
    case DENIED:
      return "denied";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
