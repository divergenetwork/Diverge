// One exposure, as a tool template names it.

import { z } from "zod";
import { Door } from "./door.js";

/**
 * One door of a tool, to be reached at a public URL. An exposure
 * is answered for as long as something has its tool, the container running
 * or not; a request to it wakes the tool, and reaches the tool's
 * program with the caller `public`.
 */
export const Expose = z.strictObject({
  /** Which door: one the image's document states. No agent is given a tool whose template exposes a door its image does not state. */
  door: Door,
  /** The last part of the URL: not empty, of letters, digits, `-`, `.`, `_` and `~`, and neither `.` nor `..`. Named only where the image's scope is `template`: no agent is given a tool of an `instance` image whose template names one. Absent, the civilization derives it from the door and from what names the tool once and for all, the same at every start. */
  path: z.string().optional(),
});
export type Expose = z.infer<typeof Expose>;
