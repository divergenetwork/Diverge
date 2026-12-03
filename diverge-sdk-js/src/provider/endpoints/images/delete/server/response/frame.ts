// What a server's response frame carries for an image deletion.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Error } from "../../../../../../shared/error.js";
import { errorPayload, readError } from "../../../codec.js";

/**
 * The image is gone, or the platforms named of it are; or a running
 * container runs it and it stays; or it is not gone for some other
 * reason. One of these on channel `0`, then the scope finishes. A
 * payload leads with one byte saying which — `0` `deleted`, `1`
 * `in_use`, `2` `unsupported`, `3` `error`, `4` `platform_not_held` —
 * and for all but the error there is nothing after it.
 *
 * In use is an answer, not an error: an image in use is one to stop
 * the container over and ask again, and a failure is not.
 */
export const Frame = z.union([
  /** The image is gone, or the platforms named of it are. Tag `0`. */
  z.literal("deleted"),
  /** A running container of the caller runs the image, and it was not deleted; nothing changed. Tag `1`. */
  z.literal("in_use"),
  /** The provider has no Store, and there was nothing to delete. Tag `2`. */
  z.literal("unsupported"),
  /** A failure; a caller should assume the image is intact. Tag `3`. */
  z.strictObject({ error: Error }),
  /** A platform named is not one the caller holds of the image, and nothing was deleted. Tag `4`. */
  z.literal("platform_not_held"),
]);
export type Frame = z.infer<typeof Frame>;

const DELETED = 0;
const IN_USE = 1;
const UNSUPPORTED = 2;
const ERROR = 3;
const PLATFORM_NOT_HELD = 4;

/** A tag, and for a failure the JSON after it. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "deleted":
      return Uint8Array.of(DELETED);
    case "in_use":
      return Uint8Array.of(IN_USE);
    case "unsupported":
      return Uint8Array.of(UNSUPPORTED);
    case "platform_not_held":
      return Uint8Array.of(PLATFORM_NOT_HELD);
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DELETED:
      return "deleted";
    case IN_USE:
      return "in_use";
    case UNSUPPORTED:
      return "unsupported";
    case PLATFORM_NOT_HELD:
      return "platform_not_held";
    case ERROR:
      return { error: readError(rest) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
