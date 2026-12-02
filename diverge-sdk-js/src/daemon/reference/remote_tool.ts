// A standalone tool on another daemon, named once and for all.

import { z } from "zod";

/**
 * The standalone tool another daemon holds, which a connected tool is
 * held from: by its template and its index there, and no other way —
 * `{"template":…,"index":…}`. Never by its name: a name names a tool
 * for now, and what a connected tool is held from is stated once and
 * for all, so that the three that name the connected tool — its
 * daemon, this, and its index — never come to name another, and a
 * link can always be written to it. An object with any other member,
 * `name` among them, does not decode. The other daemon reads it as a
 * `Tool`, by that pair.
 */
export const RemoteTool = z.strictObject({
  /** The template the tool was made from on its daemon, by id. */
  template: z.string(),
  /** The tool's number among all tools that daemon ever made from that template. */
  index: z.number().int().nonnegative(),
});
export type RemoteTool = z.infer<typeof RemoteTool>;
