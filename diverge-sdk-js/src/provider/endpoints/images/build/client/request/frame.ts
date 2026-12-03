// What a client's request frame carries for an image build.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { some } from "../../../../../../shared/platform.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, readStrings, writeStrings } from "../../../codec.js";
import * as context from "./context.js";

/**
 * Build an image on the provider, from a Containerfile, into the
 * caller's Store.
 *
 * What the build produces is named by its manifest digest, and by
 * nothing the caller chose; a digest the caller already owns adds
 * nothing and answers `exists`. The Containerfile is the whole
 * recipe: what it may `FROM` is what the provider can obtain, and
 * what it may `COPY` is the context, or nothing.
 *
 * The provider's build tool says things as it goes: zero or more
 * `output` lines, then exactly one of `built`, `exists`,
 * `insufficient_capacity`, `context_held`, `unsupported`,
 * `platform_unsupported` and `error`.
 *
 * Postcard after the tag, as the rest of the Store's requests are.
 */
export const Frame = z.object({
  /** The Containerfile, verbatim. */
  containerfile: z.string(),
  /** The directory of one of the caller's volumes that is the build's context and working directory, or none. One postcard byte, `0` for none and `1` followed by the context. */
  context: context.Context.nullable(),
  /** The platforms to build for: one or more, each once, each a platform string. One builds an image for it; several build an index over them. */
  platforms: some,
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 16;

/** The tag, then the frame as postcard. */
export function encode(frame: Frame): Uint8Array {
  return tagged(
    TAG,
    postcard(frame, (w, f) => {
      w.string(f.containerfile);
      w.option(f.context, context.writeContext);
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
  return Frame.parse(
    body(rest, (r) => ({
      containerfile: r.string(),
      context: r.option(context.readContext),
      platforms: readStrings(r),
    })),
  );
}
