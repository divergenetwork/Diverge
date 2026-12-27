// What is done to agent templates that exist.

import { z } from "zod";

/**
 * The actions over agent templates that exist, which a grant reaches as far as its `within` says.
 * Snake case on the wire: `"get"`, `"delete"`, `"list"`.
 *
 * - `get`: Get one, as `agents.templates.get` does.
 * - `delete`: Delete one, as `agents.templates.delete` does.
 * - `list`: List them, as `agents.templates.list` does; the list sends what the grant reaches.
 */
export const Over = z.enum(["get", "delete", "list"]);
export type Over = z.infer<typeof Over>;
