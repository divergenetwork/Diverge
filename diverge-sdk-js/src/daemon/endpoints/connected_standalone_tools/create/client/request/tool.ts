// The tool a create holds, as its daemon names it once and for all.

import { z } from "zod";

/**
 * The tool another daemon holds, as a create names it: by its
 * template and its index there, and no other way —
 * `{"template":…,"index":…}`. Never by its name: a name names a tool
 * for now, and what a connected tool is held from is stated once and
 * for all, so that a link can always be written to it. An object with
 * any other member, `name` among them, does not decode. What is kept
 * and listed is a `reference.Tool`, as it was: a connected tool held
 * by its tool's name from before this rule is listed as it was held.
 */
export const Tool = z.strictObject({
  /** The template the tool was made from on its daemon, by id. */
  template: z.string(),
  /** The tool's number among all tools that daemon ever made from that template. */
  index: z.number().int().nonnegative(),
});
export type Tool = z.infer<typeof Tool>;
