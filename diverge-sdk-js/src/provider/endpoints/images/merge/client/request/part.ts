// One source of a merge.

import { z } from "zod";
import { some } from "../../../../../../shared/platform.js";
import type { Reader, Writer } from "../../../../postcard.js";
import { readStrings, writeStrings } from "../../../codec.js";

/**
 * One image a merge takes platforms from, and which. The image is one
 * the caller holds, by its digest; the platforms are among the ones it
 * holds of it — its `platforms`, not merely the ones its manifest
 * names. A source may hold platforms the merge does not take, and two
 * sources may hold the same platform: what is taken from each is what
 * is named here.
 */
export const Part = z.object({
  /** Which image, by its manifest digest, `<algorithm>:<hex>`. */
  digest: z.string(),
  /** The platforms to take from it: one or more, each once, each a platform string. A list that is empty does not decode. */
  platforms: some,
});
export type Part = z.infer<typeof Part>;

/** The part as postcard. */
export function writePart(writer: Writer, part: Part): void {
  writer.string(part.digest);
  writeStrings(writer, part.platforms);
}

/** The part, read from postcard. */
export function readPart(reader: Reader): Part {
  return { digest: reader.string(), platforms: readStrings(reader) };
}
