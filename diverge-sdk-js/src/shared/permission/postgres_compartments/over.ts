// What is done to compartments.

import { z } from "zod";

/**
 * The actions over compartments, which a grant reaches as far as its `within` says.
 * Snake case on the wire: `"get"`, `"list"`, `"delete"`, `"create"`, `"connect"`.
 *
 * - `get`: Get one, as `postgres.compartments.get` does.
 * - `list`: List them, as `postgres.compartments.list` does; the list sends what the grant reaches.
 * - `delete`: Delete one, with every table in it, as `postgres.compartments.delete` does.
 * - `create`: Make one before any connection has, as `postgres.compartments.create` does. A
 *   compartment not made yet has no tag, so a grant that reaches by tag alone allows no create.
 * - `connect`: Open a Postgres connection into one, as `postgres.compartments.connect` does:
 *   every statement the compartment's role may run, over everything the compartment holds.
 */
export const Over = z.enum(["get", "list", "delete", "create", "connect"]);
export type Over = z.infer<typeof Over>;
