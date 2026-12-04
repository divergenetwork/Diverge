// What a server's response frame carries for a FUSE serve.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../../wire/encode.js";
import { Error } from "../../../../../../../shared/error.js";

/**
 * The subtree is served, or the news that it will not be. A payload
 * leads with one byte saying which — `0` `serving`, `1` `error` — and
 * the rest is that variant's own bytes, of which `serving` has none.
 *
 * | the scope | means |
 * |-----------|-------|
 * | a serving, then quiet, and stays open | the subtree is served, and every ask the server opens is answered on its channel |
 * | a serving, then a finish | the server cancelled |
 * | an error, then a finish | it was not served: the path is not a directory of the container, or is one the proxy leaves out |
 *
 * Exactly one response, first. Nothing else comes on channel `0`; the
 * answers to asks come on the asks' channels.
 */
export const Frame = z.union([
  /** The subtree is served, and asks may be opened. Tag `0`. */
  z.literal("serving"),
  /** A failure. Tag `1`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const SERVING = 0;
const ERROR = 1;

/** The tag, and for the error its JSON. */
export function encode(frame: Frame): Uint8Array {
  return frame === "serving" ? tagged(SERVING) : tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case SERVING:
      return "serving";
    case ERROR: {
      const parsed = Error.safeParse(jsonOf(rest));
      if (!parsed.success) {
        throw new DecodeError("body", undefined, parsed.error);
      }
      return { error: parsed.data };
    }
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
