// What a client's request frame carries for an image deletion.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { valid } from "../../../../../../shared/platform.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, readStrings, writeStrings } from "../../../codec.js";

/**
 * Zero or more platforms, each a platform string and each once: a
 * string that is none, or one named twice, does not decode.
 */
const distinct = z.array(z.string()).superRefine((platforms, context) => {
  platforms.forEach((platform, index) => {
    if (!valid(platform)) {
      context.addIssue({ code: "custom", message: "a platform is `<os>/<architecture>` or `<os>/<architecture>/<variant>`" });
      return;
    }
    if (platforms.slice(0, index).includes(platform)) {
      context.addIssue({ code: "custom", message: "a platform is named once" });
    }
  });
});

/**
 * Destroy an image in the caller's Store, or some of its platforms.
 *
 * 1. **No platform named, the whole image.** With `platforms` empty
 *    the caller's ownership of the image goes.
 * 2. **Named, those platforms and no other.** The caller's record of
 *    the image holds the platforms named no longer; the digest is the
 *    image still, and a listing reports fewer `platforms` than
 *    `manifest_platforms`.
 * 3. **All of them, or none.** A platform named that the caller does
 *    not hold of the image is `platform_not_held`, and nothing is
 *    removed. A platform named twice does not decode.
 * 4. **Every platform held, named, is the whole image.**
 * 5. **Nothing shared is lost.** What goes is the caller's record; a
 *    blob anything else still reaches stays.
 *
 * A caller cannot delete an image it does not own, nor probe for what
 * exists by deleting and reading the error. It is not undoable and
 * there is no confirmation. An image a running container of the
 * caller runs is never deleted: the provider answers `in_use`.
 */
export const Frame = z.object({
  /** Which image, by its manifest digest, `<algorithm>:<hex>`. */
  digest: z.string(),
  /** The platforms to delete of it: each once, each a platform string. Empty, the whole image. */
  platforms: distinct,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 20;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  return tagged(
    TAG,
    postcard(frame, (w, f) => {
      w.string(f.digest);
      writeStrings(w, f.platforms);
    }),
  );
}

/** The tag checked, then the postcard read and its platforms checked. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return Frame.parse(body(rest, (r) => ({ digest: r.string(), platforms: readStrings(r) })));
}
