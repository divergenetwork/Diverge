// What a server's response frame carries for a container FUSE serve.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * The subtree is served, or the news that it will not be. A payload
 * leads with one byte saying which — `0` for `serving`, `1` for
 * `error` — and the rest is that variant's own JSON, of which only
 * the error has any.
 *
 * | the scope | means |
 * |-----------|-------|
 * | a serving, then quiet, and stays open | the proxy serves the subtree, and every ask the caller opens is answered on its channel |
 * | a serving, then a finish | the caller cancelled, or the container ended |
 * | an error, then a finish | it was not served: no container of the caller's runs under the id, the path is not a directory of it, or the proxy refused |
 *
 * Exactly one response, first.
 */
export const Frame = z.union([
  /** The proxy serves the subtree, and asks may be opened. Tag `0`. */
  z.literal("serving"),
  /** A failure: `{"kind":"missing"}` for an id under which no container of the caller's runs, and otherwise the proxy's own words for the path. Tag `1`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const SERVING = 0;
const ERROR = 1;

/** The frame as its payload. */
export function encode(frame: Frame): Uint8Array {
  return frame === "serving" ? Uint8Array.of(SERVING) : tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload; a tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case SERVING:
      return "serving";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
