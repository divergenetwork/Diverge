// What a client's request frame carries for an image stat.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { encode as postcard } from "../../../../postcard.js";
import { body } from "../../../codec.js";

/**
 * Examine one image in the caller's Store: what it was built from.
 *
 * The one member is an image's digest from a listing. A caller cannot
 * examine an image it does not own, and cannot probe for what exists
 * by asking and reading the error — the provider resolves a digest
 * against the caller's own Store, and nothing else.
 */
export const Frame = z.object({
  /** Which image, by its manifest digest, `<algorithm>:<hex>`. */
  digest: z.string(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 15;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, postcard(frame, (w, f) => w.string(f.digest)));
}

/** The tag checked, then the postcard read. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return body(rest, (r) => ({ digest: r.string() }));
}
