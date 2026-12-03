// The image, owned already.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/** The build produced a digest the caller already owns in its Store: nothing was added, and the image the caller has is the one it asked for. */
export const Exists = z.object({
  /** The manifest digest the build produced, `<algorithm>:<hex>`. */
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
