// The image's document, as the wire carries it parsed.

import { z } from "zod";

import { Description } from "../../description.js";
import { Chat } from "./chat.js";
import { falseOr } from "./false_or.js";
import { Mode } from "./mode.js";
import { Name } from "./name.js";
import { Scope } from "./scope.js";
import { StructuredDecisions } from "./structured_decisions.js";

/**
 * What every document has, whichever of the two it is: the image's
 * own name, what it is in one line, the JSON Schema of its arguments,
 * the memory and the disk a container of it needs, in bytes, and
 * the prose beneath the frontmatter.
 */
const common = {
  name: Name,
  description: Description,
  schema: z.json(),
  memory: z.number().int().nonnegative(),
  disk: z.number().int().nonnegative(),
  body: z.string(),
};

/**
 * What a tool's document has, and no agent's: the two doors of its
 * program. `frontend`: whether it serves pages beneath
 * `/frontend`. `api`: whether it serves an API beneath `/api`. Each
 * `true` only where the frontmatter says so; absent, `false`.
 */
const doors = {
  frontend: z.boolean().optional(),
  api: z.boolean().optional(),
};

/**
 * An agent's image's document: `"type":"agent"`. What every document
 * has, and how the program chats and makes structured decisions, at
 * least one of the two an object. It has no `mode` and no `scope`,
 * and neither door: an agent's program serves no frontend and no API,
 * and a document that states `frontend` or `api` is no agent's.
 */
export const Agent = z
  .strictObject({
    type: z.literal("agent"),
    ...common,
    chat: falseOr(Chat).optional(),
    structured_decisions: falseOr(StructuredDecisions).optional(),
  })
  .refine((agent) => typeof agent.chat === "object" || typeof agent.structured_decisions === "object");
export type Agent = z.infer<typeof Agent>;

/**
 * A tool's image's document: `"type":"tool"`. What every document
 * has, its two doors, the `mode` its tools are kept by and the
 * `scope` a dependency tool of it is shared by, both required. One
 * tool's image is used two ways, and does not say which: made into a
 * standalone tool by hand from a tool template, where its `scope` is
 * not read, and declared as a dependency by an agent's program, where
 * it is.
 */
export const Tool = z.strictObject({
  type: z.literal("tool"),
  ...common,
  ...doors,
  mode: Mode,
  scope: Scope,
});
export type Tool = z.infer<typeof Tool>;

/**
 * `/.diverge/DIVERGE.md`, parsed: an agent's image's document or a
 * tool's, told apart by `type`. An image is one of the two and never
 * both.
 */
export const Document = z.union([Agent, Tool]);
export type Document = z.infer<typeof Document>;
