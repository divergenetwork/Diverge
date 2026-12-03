// The image, as the registry holds it.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/** The image published: the registry holds it under the repository named, with every tag asked for. */
export const Published = z.object({
  /** The manifest digest the registry holds it by, `<algorithm>:<hex>`: the image's own. It is `<registry>/<name>@<digest>` there from now on. */
  digest: z.string(),
});
export type Published = z.infer<typeof Published>;

/** As postcard. */
export function writePublished(writer: Writer, published: Published): void {
  writer.string(published.digest);
}

/** Read from postcard. */
export function readPublished(reader: Reader): Published {
  return { digest: reader.string() };
}
