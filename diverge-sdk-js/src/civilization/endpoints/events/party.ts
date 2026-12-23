// One end of an edge: who sent, or who received.

import { z } from "zod";
import { Owner } from "../../key/owner.js";

/**
 * One party to an event, named once and for all by what never changes
 * and never by its name: an account by its identity, an agent by its
 * template and its index among those made from that template, and a
 * tool by its template and whose it is. Internally tagged on the wire
 * by `kind`, snake case: `{"kind":"account","issuer":…,"subject":…}`,
 * `{"kind":"agent","template":…,"index":…}`,
 * `{"kind":"tool","template":…,"owner":…}`.
 *
 * Another civilization's tool, which an agent here lists, is a party as
 * any tool is: its owner the civilization it is on.
 */
export const Party = z.discriminatedUnion("kind", [
  /** An account, or an administrator, over an endpoint: its identity. A receiver where a tool of this civilization's asked an agent of the account's over a connect the account holds to it. */
  z.object({ kind: z.literal("account"), issuer: z.string(), subject: z.string() }),
  /** An agent, by its template and its index among the agents made from it. */
  z.object({ kind: z.literal("agent"), template: z.string(), index: z.number().int().nonnegative() }),
  /** A tool: see `tools`. The tool template it was made from, by id, and whose it is: the agent, nobody in particular, or another civilization — a tool an agent here lists from it, which is called by that agent and may ask it something. The agent's name is not carried: a party is told apart by what never changes. */
  z.object({ kind: z.literal("tool"), template: z.string(), owner: Owner }),
]);
export type Party = z.infer<typeof Party>;
