// The image, owned already.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/** The caller already owns the digest in its Store: nothing was pushed, nothing moved, and the image the caller has is the one it named. */
export const Exists = z.object({
  /** The manifest digest, `<algorithm>:<hex>`, as the request named it. */
  digest: z.string(),
});
export type Exists = z.infer<typeof Exists>;

/** As postcard. */
export function writeExists(writer: Writer, exists: Exists): void {
  writer.string(exists.digest);
}

/** Read from postcard. */
export function readExists(reader: Reader): Exists {
  return { digest: reader.string() };
}
