// The image, built.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/** The image built into the caller's Store: what a listing will report it by, less the time, which is now. */
export const Built = z.object({
  /** The manifest digest of the image as the provider holds it, `<algorithm>:<hex>`: what a container request names. */
  digest: z.string(),
  /** Its size in BYTES, as the provider counts it against the Store's capacity. */
  bytes: z.number().int().nonnegative(),
});
export type Built = z.infer<typeof Built>;

/** As postcard. */
export function writeBuilt(writer: Writer, built: Built): void {
  writer.string(built.digest).varint(built.bytes);
}

/** Read from postcard. */
export function readBuilt(reader: Reader): Built {
  return { digest: reader.string(), bytes: reader.varint() };
}
