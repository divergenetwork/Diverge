// What a client's request frame carries for an image merge.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { encode as postcard } from "../../../../postcard.js";
import { body } from "../../../codec.js";
import * as part from "./part.js";

/**
 * Make one image of the platforms of several the caller holds: a new
 * image, an index whose entries are exactly the platforms named, each
 * the platform's own image as its source holds it. Its sources are as
 * they were, and no layer is copied.
 *
 * 1. **Each source is the caller's.** Otherwise `not_found`.
 * 2. **Each platform taken is held.** Otherwise `platform_not_held`.
 * 3. **Each platform once.** A platform named by two parts, or twice
 *    in one, is `platform_repeated`.
 * 4. **One form.** The index is written the same way whatever the
 *    order of the request — its entries ordered by platform — so the
 *    same platforms of the same images are the same digest on every
 *    provider; a digest the caller owns already is `exists`.
 *
 * Postcard after the tag, as the rest of the Store's requests are.
 */
export const Frame = z.object({
  /** The sources, and what is taken from each. One or more. */
  images: z.array(part.Part),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 18;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, postcard(frame, (w, f) => w.seq(f.images, part.writePart)));
}

/** The tag checked, then the postcard read and each part's platforms checked. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return Frame.parse(body(rest, (r) => ({ images: r.seq(part.readPart) })));
}
