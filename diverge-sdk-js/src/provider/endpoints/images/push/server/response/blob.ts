// A blob pulled from the caller.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/**
 * One blob the provider pulled from the caller and verified: the push's
 * progress. Sent once per blob the provider asked the caller for,
 * after its bytes arrived whole and hashed to its digest, and never
 * for a blob the provider held already or took from a registry.
 */
export const Blob = z.object({
  /** The blob's digest, `<algorithm>:<hex>`. */
  digest: z.string(),
  /** Its size in BYTES. */
  bytes: z.number().int().nonnegative(),
});
export type Blob = z.infer<typeof Blob>;

/** As postcard. */
export function writeBlob(writer: Writer, blob: Blob): void {
  writer.string(blob.digest).varint(blob.bytes);
}

/** Read from postcard. */
export function readBlob(reader: Reader): Blob {
  return { digest: reader.string(), bytes: reader.varint() };
}
