// The image a merge made.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/** The image a merge made, now in the caller's Store. */
export const Merged = z.object({
  /** The manifest digest of the new image, `<algorithm>:<hex>`: the digest of the index the provider wrote. */
  digest: z.string(),
  /** Its size in BYTES: every blob it reaches and its manifests, as the provider counts them. */
  bytes: z.number().int().nonnegative(),
});
export type Merged = z.infer<typeof Merged>;

/** As postcard. */
export function writeMerged(writer: Writer, merged: Merged): void {
  writer.string(merged.digest).varint(merged.bytes);
}

/** Read from postcard. */
export function readMerged(reader: Reader): Merged {
  return { digest: reader.string(), bytes: reader.varint() };
}
