// One exposure, as a get and a list answer it.

import { z } from "zod";
import { Door } from "./door.js";

/**
 * Where one `Expose` of a tool is reached: the door, the path it has, and
 * its URL. A tool's exposures are its template's, in order, for as long as
 * something has the tool.
 */
export const Exposure = z.object({
  /** Which door. */
  door: Door,
  /** The last part of its URL: the entry's own, or the one the civilization derived. */
  path: z.string(),
  /** The whole URL: the address the public reaches the civilization at, a `/`, and the path. */
  url: z.string(),
});
export type Exposure = z.infer<typeof Exposure>;
