// What a server's response frame carries for an image build.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import * as built from "./built.js";
import * as exists from "./exists.js";

/**
 * A line the build said; the image built; the word that the caller
 * owns it already; a refusal; or the news that the provider could not
 * build it. Zero or more `output` frames, then exactly one of the
 * rest, then the finish. A payload leads with one byte saying which —
 * `0` `output`, `1` `built`, `2` `exists`, `3`
 * `insufficient_capacity`, `4` `context_held`, `5` `unsupported`, `6`
 * `error`, `7` `platform_unsupported` — and the rest is the line's,
 * the image's postcard, the error's JSON, or nothing. The refusals
 * are answers, not errors; output is text, shown and not parsed.
 */
export const Frame = z.union([
  /** A line of the build's output, as the build tool wrote it. Tag `0`. */
  z.strictObject({ output: z.string() }),
  /** The image is in the caller's Store. Tag `1`. */
  z.strictObject({ built: built.Built }),
  /** The build produced a digest the caller already owns, and nothing was added. Tag `2`. */
  z.strictObject({ exists: exists.Exists }),
  /** The Store has no room for the image, and nothing exists. Tag `3`. */
  z.literal("insufficient_capacity"),
  /** Something holds the volume the context names, and nothing exists. Tag `4`. */
  z.literal("context_held"),
  /** The provider has no Store, and nothing exists. Tag `5`. */
  z.literal("unsupported"),
  /** A failure; the output before it says more. Tag `6`. */
  z.strictObject({ error: Error }),
  /** The provider does not build for a platform the request names, and nothing exists. Tag `7`. */
  z.literal("platform_unsupported"),
]);
export type Frame = z.infer<typeof Frame>;

const OUTPUT = 0;
const BUILT = 1;
const EXISTS = 2;
const INSUFFICIENT_CAPACITY = 3;
const CONTEXT_HELD = 4;
const UNSUPPORTED = 5;
const ERROR = 6;
const PLATFORM_UNSUPPORTED = 7;

const BARE = {
  insufficient_capacity: INSUFFICIENT_CAPACITY,
  context_held: CONTEXT_HELD,
  unsupported: UNSUPPORTED,
  platform_unsupported: PLATFORM_UNSUPPORTED,
} as const;

/** The tag, then the postcard, the error's JSON, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (typeof frame === "string") {
    return Uint8Array.of(BARE[frame]);
  }
  if ("output" in frame) {
    return tagged(OUTPUT, postcard(frame.output, (w, line) => w.string(line)));
  }
  if ("built" in frame) {
    return tagged(BUILT, postcard(frame.built, built.writeBuilt));
  }
  if ("exists" in frame) {
    return tagged(EXISTS, postcard(frame.exists, exists.writeExists));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case OUTPUT:
      return { output: body(rest, (r) => r.string()) };
    case BUILT:
      return { built: body(rest, built.readBuilt) };
    case EXISTS:
      return { exists: body(rest, exists.readExists) };
    case INSUFFICIENT_CAPACITY:
      return "insufficient_capacity";
    case CONTEXT_HELD:
      return "context_held";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    case PLATFORM_UNSUPPORTED:
      return "platform_unsupported";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
