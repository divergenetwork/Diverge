// What a link is to.

import { z } from "zod";
import { DaemonId } from "../endpoints/daemons/id.js";
import type { Tab } from "./tab.js";

/** An index: a whole number, never negative. */
const Index = z.number().int().nonnegative();

/** An agent, once and for all: its template and its index. */
export const Agent = z.strictObject({ template: z.string(), index: Index });
export type Agent = z.infer<typeof Agent>;

/**
 * The thing a link is to, named once and for all: rule 3. A connected
 * tool's `daemon` is the ID of the record the daemon the link is read
 * against keeps of the other one, its `template` and `tool_index` the
 * tool there, its `index` its number among those held from that tool.
 * A dependency tool's `agent` is the one agent it is for, and absent
 * where its scope is `template`.
 */
export const Target = z.discriminatedUnion("type", [
  z.strictObject({ type: z.literal("account"), issuer: z.string(), subject: z.string() }),
  z.strictObject({ type: z.literal("agent"), template: z.string(), index: Index }),
  z.strictObject({ type: z.literal("standalone_tool"), template: z.string(), index: Index }),
  z.strictObject({ type: z.literal("connected_standalone_tool"), daemon: DaemonId, template: z.string(), tool_index: Index, index: Index }),
  z.strictObject({ type: z.literal("dependency_tool"), template: z.string(), agent: Agent.optional() }),
]);
export type Target = z.infer<typeof Target>;

/** The family's word, as a link writes it, by the target's type. */
export const FAMILY = {
  account: "accounts",
  agent: "agents",
  standalone_tool: "standalone-tools",
  connected_standalone_tool: "connected-standalone-tools",
  dependency_tool: "dependency-tools",
} as const satisfies Record<Target["type"], string>;

/**
 * Whether a thing of the target's kind has the tab: rule 4. Whether
 * this one does — a tool whose image declares no frontend has none —
 * is found when the link is pressed.
 */
export function has(target: Target, tab: Tab): boolean {
  switch (target.type) {
    case "account":
    case "connected_standalone_tool":
      return tab === "logs";
    case "agent":
      return tab !== "frontend";
    case "standalone_tool":
    case "dependency_tool":
      return true;
  }
}
