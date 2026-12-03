// The image, pushed.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";
import { Source } from "../../../../../../shared/containers/response/source.js";
import { readSource, writeSource } from "../../../codec.js";

/** The image pushed into the caller's Store: what a listing will report it by, less the time, which is now — and where it came from. */
export const Pushed = z.object({
  /** The manifest digest of the image as the provider holds it, `<algorithm>:<hex>`: the request's. */
  digest: z.string(),
  /** Its size in BYTES, as the provider counts it against the Store's capacity. */
  bytes: z.number().int().nonnegative(),
  /** Where the provider took it from: a registry it uses, or the caller, who proved it holds it. Never `store`: a digest the caller owns is `exists`. */
  source: Source,
});
export type Pushed = z.infer<typeof Pushed>;

/** As postcard. */
export function writePushed(writer: Writer, pushed: Pushed): void {
  writer.string(pushed.digest).varint(pushed.bytes);
  writeSource(writer, pushed.source);
}

/** Read from postcard. */
export function readPushed(reader: Reader): Pushed {
  return { digest: reader.string(), bytes: reader.varint(), source: readSource(reader) };
}
