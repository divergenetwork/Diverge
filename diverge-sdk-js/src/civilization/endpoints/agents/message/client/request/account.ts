// The account whose agent a message is for, and the agent as named.

import { z } from "zod";
import { Identity } from "../../../../../../shared/identity.js";
import { AccountAgent } from "../../../../../../shared/mcp/attestation/account_agent.js";
import { Agent } from "../../../../../../civilization/reference/agent.js";

/**
 * The account another civilization's agent is held by, named as the caller
 * attestation names a client: its identity, `{"issuer":…,"subject":…}`.
 */
export const Account = z.object({
  ...Identity.shape,
});
export type Account = z.infer<typeof Account>;

/**
 * The agent a message is for, as the request names it: one of this
 * civilization's, by a `reference.Agent`, or — beside an `Account` — one
 * that account holds here, by the four members of an `AccountAgent`.
 * Untagged JSON: the four-member object is read first, and an object
 * that is neither does not decode.
 */
export const Recipient = z.union([
  /**
   * An agent an account holds here, as the caller attestation names
   * it: `{"civilization_issuer":…,"civilization_subject":…,"template":…,"index":…}`.
   */
  AccountAgent,
  /** One of this civilization's agents: `{"name":…}` or `{"template":…,"index":…}`. */
  Agent,
]);
export type Recipient = z.infer<typeof Recipient>;
