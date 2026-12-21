import { z } from "zod";
import { Identity } from "../../../../../../shared/identity.js";
import { Via } from "../../../../../../shared/via.js";

/**
 * The account another daemon's agent is of, named as the caller
 * attestation names a client: its identity, and whom it asks for —
 * `{"issuer":…,"subject":…}`, with `"via":[…]` beside them where the
 * connect held for the agent came with one. A connect that came through
 * other daemons is read as the last one's, each having added the client
 * it relayed for — see `Via` — so two agents with the same template and
 * index behind one account are two agents where their `via` differ.
 * Absent and empty are one `via`.
 */
export const Account = z.object({
  ...Identity.shape,
  /** Whom the account asks for: see `Via`. Absent, itself. */
  via: Via.optional(),
});
export type Account = z.infer<typeof Account>;

/** The clients the account asks for, furthest first: none where `via` is absent. */
export function chain(account: Account): Identity[] {
  return account.via ?? [];
}
