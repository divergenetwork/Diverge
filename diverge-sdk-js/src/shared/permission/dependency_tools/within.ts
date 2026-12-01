// Every dependency tool, the agent's attached dependency tools, the
// dependency tools listed, or only these.

import { z } from "zod";
import { Tags } from "../tags.js";
import { Listed } from "./listed.js";

/**
 * How far a grant over dependency tools reaches: every one there is, the
 * dependency tools attached to the agent holding the grant, the
 * dependency tools listed, or only those the `Tags` let through. Flat on
 * the wire: the string `"any"`, the string `"attached"`, the object
 * `{"tools":[…]}`, or the tags object as it is. `"attached"` names
 * nothing and reaches the dependency tools on the other side of an
 * attachment from the container that holds the grant, judged at every
 * request, whether or not any of them runs. For an agent, the dependency tools its latest registration declared.
 * Held by a tool's container it reaches nothing: a tool is attached
 * to agents, and no dependency tool is attached to a tool. See
 * `agents.Within` for the same word the other way. `{"tools":[…]}`
 * reaches exactly the dependency tools listed and no other, whatever
 * their tags or their attachments. An empty list reaches nothing.
 * `"self"` names nothing and reaches exactly one record: the dependency tool
 * whose container holds the grant. Held by a container of another
 * kind it reaches nothing. It is not `"attached"`: a container is
 * not attached to itself.
 */
export const Within = z.union([
  z.literal("any"),
  z.literal("attached"),
  z.literal("self"),
  Listed,
  Tags,
]);
export type Within = z.infer<typeof Within>;
