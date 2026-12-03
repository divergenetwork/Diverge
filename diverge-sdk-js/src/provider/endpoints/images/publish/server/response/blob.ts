// A blob uploaded to the registry.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/**
 * One blob the provider uploaded to the registry: the publish's
 * progress. Sent once per blob the registry took from the provider,
 * after the registry accepted it whole, and never for a blob the
 * registry held already.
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
