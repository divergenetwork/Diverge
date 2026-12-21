// Where the daemon stands with a provider.

import { z } from "zod";
import { Frame as Info } from "../../../provider/endpoints/info/server/response/frame.js";

/**
 * The daemon's standing with one provider, as a list or a get
 * reports it: no connection; at least one connection the daemon
 * uses, with what the provider answered the daemon's `info` ask,
 * cached for the connection's life; or a connection the daemon holds
 * open and never uses, the provider having answered a version that is
 * not the daemon's own. The daemon keeps any number of connections to
 * a provider, and the standing is the provider's, whatever their
 * number. An object tagged by `type`.
 */
export const Status = z.discriminatedUnion("type", [
  /** The daemon holds no connection to the provider. `reason`, in the daemon's words: why its last dial did not make a connection, or that its last connection ended; absent for a provider no connection was yet made or tried with, and for one that is disabled. A provider the daemon dials is dialled again five seconds after a dial that failed, whatever it says. */
  z.object({ type: z.literal("disconnected"), reason: z.string().optional() }),
  /** The daemon holds a connection it uses, and this is what the provider answered its `info` ask. */
  z.object({ type: z.literal("connected"), info: Info }),
  /** The daemon holds a connection it never uses: the provider's version is not the daemon's. */
  z.object({ type: z.literal("different_version"), info: Info }),
]);
export type Status = z.infer<typeof Status>;

/** Whether the daemon uses the provider now: `connected`, and nothing else. */
export function connected(status: Status): boolean {
  return status.type === "connected";
}
