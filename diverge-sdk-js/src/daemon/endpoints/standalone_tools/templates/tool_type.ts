// What tells a tool template from an agent template.

import { z } from "zod";
import { Expose } from "../../../expose/expose.js";
import { skipEmpty } from "../../../../wire/encode.js";

/**
 * `"type":"tool"`, and what only a tool template has beside it: what
 * tells a tool template from an agent template. Flat among the
 * template's members. How every tool made from the template is kept
 * running is not here: it is the image's own to say, the `mode` of
 * its document.
 */
export const ToolType = z.object({
  type: z.literal("tool"),
  /** What of every tool made from the template is reached at a public URL. A tool template's alone. Inside the hash; absent when empty, so a template that exposes nothing hashes as it did before this member was. */
  expose: skipEmpty(z.array(Expose)),
});
export type ToolType = z.infer<typeof ToolType>;
