// What a client's request frame carries for an image publish.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Reference } from "../../../../../../shared/containers/request/reference.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, readReference, readStrings, writeReference, writeStrings } from "../../../codec.js";
import { Credential, readCredential, writeCredential } from "./credential.js";

/**
 * Publish an image the caller holds to a registry.
 *
 * 1. **The image is the caller's.** Any other digest is `not_found`.
 * 2. **Whole, or not at all.** A publish sends every platform the
 *    image's manifest names; an image that holds only some is
 *    `incomplete`.
 * 3. **A registry the provider lists.** Any other is
 *    `registry_unlisted`.
 * 4. **As it is held.** Byte for byte, so the registry holds it by the
 *    digest the Store does.
 * 5. **The tags, or none.** With none, the image is published by its
 *    digest alone: `<registry>/<name>@<digest>`.
 * 6. **Recorded.** `published` adds the reference to the image's
 *    `references`, unless it is there already.
 *
 * Postcard after the tag, as the rest of the Store's requests are.
 */
export const Frame = z.object({
  /** Which image, by its manifest digest, `<algorithm>:<hex>`. */
  digest: z.string(),
  /** Where it goes: the registry, and the repository path there. */
  reference: Reference,
  /** The tags to put on it there, each one to 128 of letters, digits, `_`, `.` and `-`, the first not `.` or `-`. Empty, by digest alone. */
  tags: z.array(z.string()),
  /** What to write as; `null` asks the registry as nobody. One postcard byte, `0` for none and `1` followed by the credential. */
  credential: Credential.nullable(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 19;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  return tagged(
    TAG,
    postcard(frame, (w, f) => {
      w.string(f.digest);
      writeReference(w, f.reference);
      writeStrings(w, f.tags);
      w.option(f.credential, writeCredential);
    }),
  );
}

/** The tag checked, then the postcard read. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return body(rest, (r) => ({
    digest: r.string(),
    reference: readReference(r),
    tags: readStrings(r),
    credential: r.option(readCredential),
  }));
}
