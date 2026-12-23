// Whose a tool is: one agent's, nobody's, or another civilization's.

import { z } from "zod";
import { Remote } from "../reference/remote.js";
import { Agent } from "./agent.js";

/**
 * Whose a tool is, as the civilization answers it: the one agent it is for,
 * once and for all, where its image's `scope` is `instance`; nobody
 * in particular, where it is `template`; or another civilization, for a
 * tool that civilization runs — that civilization and the way to it, as the
 * request that listed it named them; such a tool is nobody's in
 * particular there. Externally tagged on the wire, snake case:
 * `{"agent":{"template":…,"index":…}}`, the string `"template"`, or
 * `{"civilization":{"civilization":…}}`.
 */
export const Owner = z.union([
  /** The one agent, once and for all: a tool's whose template's image's `scope` is `instance`. */
  z.strictObject({ agent: Agent }),
  /** Nobody in particular: a tool's whose template's image's `scope` is `template`. */
  z.literal("template"),
  /** Another civilization: see `Remote`. */
  z.strictObject({ civilization: Remote }),
]);
export type Owner = z.infer<typeof Owner>;
