// The agent as a patch sees it.

import { z } from "zod";
import { Listing } from "./listing.js";

/**
 * The members of an agent an edit may change, as one JSON document — and what
 * its result must be again: every member present, a member the patch takes away
 * read as absent or empty, and no member this type does not have. Every member
 * is the agent's own: nothing the template says is in this document, and no
 * patch reaches it.
 *
 * # The tools
 *
 * `tools` is the one member a create does not name: an agent is made
 * with none, and given them by an edit. It is an object, keyed by
 * tool template, so that one tool is added by one `add` and taken by
 * one `remove`, each naming its own key and reading nothing of the
 * rest: `{"op":"add","path":"/tools/<id>","value":{}}`,
 * `{"op":"remove","path":"/tools/<id>"}`. It is the one member that
 * changes while the agent's container runs, whatever the agent is
 * doing: see `edit` for how each change is made.
 *
 * # What is not here
 *
 * The template, the index, who made the agent and when: none of them
 * changes after the create. Nor is what the agent's program declares:
 * the tools it has as dependencies are its registration's to say.
 */
export const Editable = z.strictObject({
  /** The name, or `null` for none. */
  name: z.string().nullable(),
  /** The tools the agent's record lists, each keyed by the id of the tool template it is made from, its value `{}`. See `Listing`. One tool to a template. */
  tools: z.record(z.string(), Listing),
});
export type Editable = z.infer<typeof Editable>;
