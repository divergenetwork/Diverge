// One agent an account holds, as the civilization holds it.

import { z } from "zod";
import { UtcDateTime } from "../../../../../../time.js";
import { Creator } from "../../../../../../../civilization/creator/creator.js";
import { Identity } from "../../../../../../../shared/identity.js";
import type { Keyed } from "../../../../../../../shared/listing/keyed.js";
import { AccountAgent } from "../../../../../../../shared/mcp/attestation/account_agent.js";
import { skipEmpty } from "../../../../../../../wire/encode.js";

/** One tool attached to an agent an account holds: `{"connected":…}`. */
export const Attached = z.object({
  /** Whether a `tools connect` for the agent is open on the tool now: one or more is `true`, none `false`. */
  connected: z.boolean(),
});
export type Attached = z.infer<typeof Attached>;

/**
 * One agent an account holds: the account, the agent's four members,
 * the tools attached to it and whether each is connected, when its
 * lease ends, its tags, when it was created and by whom. A list sends
 * them oldest created first, and sends one again, changed, when a tool
 * attached to it comes to be connected or stops being so.
 */
export const Agent = z.object({
  /** The account that holds the agent, by identity. */
  identity: Identity,
  /** The agent: the civilization it is of, its template and its index there. Flattened, so its four members are this object's own. */
  ...AccountAgent.shape,
  /** The tools attached to it, keyed by tool template id, sorted bytewise: the tools a connect for it may name, each with whether it is connected — see `Attached`. Absent when empty. */
  tools: skipEmpty(z.record(z.string(), Attached)),
  /** When its lease ends, unless it is renewed first: seven days after it was created or last renewed. On the wire an RFC 3339 timestamp in UTC. */
  expires: UtcDateTime,
  /** Its tags, sorted bytewise. Absent when empty. */
  tags: skipEmpty(z.array(z.string())),
  /** When the create made it. On the wire an RFC 3339 timestamp in UTC. */
  created: UtcDateTime,
  /** Who created it: the client, over an endpoint. One `Creator`, the direct maker. */
  creator: Creator,
});
export type Agent = z.infer<typeof Agent>;

/** Keyed by the account and the agent's four members, which do not change while it is listed. */
export const key: Keyed<Agent> = (agent) => [
  agent.identity,
  { civilization_issuer: agent.civilization_issuer, civilization_subject: agent.civilization_subject, template: agent.template, index: agent.index },
];
