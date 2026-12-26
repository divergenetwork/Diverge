// What a stat says about an image.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";
import * as image from "../../../list/server/response/image.js";

/** What a stat says about an image: what a listing says. */
export const Stat = z.object({
  /** The image as a listing reports it. */
  image: image.Image,
});
export type Stat = z.infer<typeof Stat>;

/** The stat as postcard. */
export function writeStat(writer: Writer, stat: Stat): void {
  image.writeImage(writer, stat.image);
}

/** The stat, read from postcard. */
export function readStat(reader: Reader): Stat {
  return { image: image.readImage(reader) };
}
