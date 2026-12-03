// The other end, verified.

import { z } from "zod";

/**
 * The identity the other end's token established: its issuer and its
 * subject, as its `Authenticator` verified them. The one identity of
 * every party: a daemon's account, a provider a daemon is connected
 * to, a daemon a provider serves. On the wire, as JSON,
 * `{"issuer": …, "subject": …}`.
 */
export const Peer = z.object({
  /** The token's `iss`. */
  issuer: z.string(),
  /** The token's `sub`. */
  subject: z.string(),
});
export type Peer = z.infer<typeof Peer>;
