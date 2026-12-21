// One remote daemon's record, as this daemon reports it.

import { z } from "zod";
import { UtcDateTime } from "../../time.js";
import { Creator } from "../../creator/creator.js";
import { DaemonId } from "./id.js";
import { Identity } from "../../../shared/identity.js";
import type { Keyed } from "../../../shared/listing/keyed.js";

/**
 * One remote daemon this daemon reaches: a record of one account of ours
 * there. The rules:
 *
 * 1. The ID is how a relay, and an agent's listing of a tool the
 *    remote runs, name it: the hash of `daemon` and `identity` — see
 *    `DaemonId` — so neither ever changes. The description, the
 *    address and the tags do.
 * 2. The remote is `daemon`, the identity the remote daemon answers a
 *    handshake as. Several records may name the same remote: each is
 *    another account of ours there.
 * 3. Ours is `identity`, the identity this daemon presents to it, one
 *    of the host's, from whatever issuer: it need not be the
 *    remote's.
 * 4. Reached by dialling `address`, over a pool of connections the
 *    daemon keeps to it: see the rules of `daemon.endpoints.daemons`.
 */
export const Daemon = z.object({
  /** The ID: what it reaches and as whom, hashed. Unique among the records. */
  id: DaemonId,
  /** What it is, in the caller's words; empty where none was given. */
  description: z.string(),
  /** The remote daemon, by the identity it answers as. */
  daemon: Identity,
  /** The identity this daemon presents to it: our account there. */
  identity: Identity,
  /** Where it is dialled: `host:port`, or a URL with a scheme of its own, as the caller wrote it. Empty where none was given: the remote is not reached until one is. */
  address: z.string(),
  /** The tags on it, sorted. */
  tags: z.array(z.string()),
  /** When it was added. */
  created: UtcDateTime,
  /** Who added it. */
  creator: Creator,
  /** How many connections this daemon has open to it now: those it keeps, whether or not anything uses them, and `0` while the remote is not reached or the record has no address. */
  connections: z.number().int().nonnegative(),
});
export type Daemon = z.infer<typeof Daemon>;

/** Keyed by the ID. */
export const key: Keyed<Daemon> = (daemon) => daemon.id;
