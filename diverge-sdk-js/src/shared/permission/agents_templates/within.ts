// Every agent template, the templates of the agents attached to the tool that asks, the templates listed,
// or only these.

import { z } from "zod";
import { Tags } from "../tags.js";
import { Listed } from "./listed.js";

/**
 * How far a grant over agent templates reaches. Flat on the wire: the
 * string `"any"`, every one; the string `"attached"`; the object
 * `{"ids":[…]}`, exactly the templates listed; or the tags object as
 * it is, a test. A string that is neither word does not decode.
 *
 * `"attached"` names nothing and reaches the templates of the agents attached to the tool that asks:
 * held by a tool, the template of every agent attached to it, and
 * every agent template a standalone tool is attached to; held by an
 * agent, nothing.
 * Every action and tagging may be held within it. There is no `self`
 * over templates: a container's own template is not attached to it.
 */
export const Within = z.union([z.literal("any"), z.literal("attached"), Listed, Tags]);
export type Within = z.infer<typeof Within>;
