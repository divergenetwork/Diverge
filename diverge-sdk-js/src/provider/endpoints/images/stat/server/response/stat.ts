// What a stat says about an image.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";
import * as image from "../../../list/server/response/image.js";

/**
 * What a listing says about an image, and what it was built from.
 *
 * The listing's `Image` sits inside this as a member rather than
 * having its members copied in, so there is one definition of what a
 * listing says. Postcard writes a nested struct as its members in
 * place, so the wire reads a listing's record with one member
 * appended. The Containerfile is not in the listing because it is as
 * long as its author made it: a caller pays for it here, one image at
 * a time.
 */
export const Stat = z.object({
  /** The image as a listing reports it. */
  image: image.Image,
  /** The Containerfile the image was built from, verbatim; `null` for an image the caller pushed or merged. One postcard byte, `0` for none and `1` followed by the text. */
  containerfile: z.string().nullable(),
});
export type Stat = z.infer<typeof Stat>;

/** The stat as postcard. */
export function writeStat(writer: Writer, stat: Stat): void {
  image.writeImage(writer, stat.image);
  writer.option(stat.containerfile, (w, text) => w.string(text));
}

/** The stat, read from postcard. */
export function readStat(reader: Reader): Stat {
  return { image: image.readImage(reader), containerfile: reader.option((r) => r.string()) };
}
