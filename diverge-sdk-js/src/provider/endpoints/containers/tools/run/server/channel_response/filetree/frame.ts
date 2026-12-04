// One change on the container's filesystem, or the news that the
// tree cannot be watched.
//
// A payload leads with one byte saying which — `0` for `filetree`,
// `1` for `error` — and the rest is that variant's own bytes: a
// `shared.filetree` frame in postcard, over the container's own root
// (one snapshot, then one frame per change, as the proxy's tree
// carries it, relayed), or the error's JSON. Frames, then a finish: the
// watch ended; an `error`, then a finish: the tree could not be
// watched, or is no longer. A snapshot comes first and may come again.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../../../wire/encode.js";
import { Error } from "../../../../../../../../shared/error.js";
import * as filetree from "../../../../../../../../shared/filetree/response/frame.js";

export const Frame = z.union([
  z.strictObject({ filetree: filetree.Frame }),
  /** A failure: the provider's word, as JSON. Tag `1`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const FILETREE = 0;
const ERROR = 1;

/** The tag, then the variant's own bytes, or the error's JSON. */
export function encode(frame: Frame): Uint8Array {
  return "error" in frame ? tagged(ERROR, json(Error, frame.error)) : tagged(FILETREE, filetree.encode(frame.filetree));
}

/** The frame out of its payload: an empty one, a tag that is neither, or a body that does not read is the `DecodeError`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  try {
    switch (tag) {
      case FILETREE:
        return { filetree: filetree.decode(rest) };
      case ERROR:
        return { error: Error.parse(jsonOf(rest)) };
    }
  } catch (cause) {
    throw new DecodeError("body", undefined, cause);
  }
  throw new DecodeError("unexpected_tag", tag);
}
