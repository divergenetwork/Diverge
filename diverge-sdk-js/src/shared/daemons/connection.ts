// One daemon connection, as the provider tells the acceptor of it.

import { z } from "zod";
import { Identity } from "../identity.js";

/**
 * A connector arriving: what the provider says of it when it opens the
 * acceptor's half of the connection. The id correlates the two
 * channels the connection is, as a container program's daemon
 * connection is correlated; the identity and the address are the
 * provider's own word — the identity it authorized the connector's
 * connection under, the peer address it saw that connection come
 * from. Who the connector is to the acceptor is the relayed
 * connection's own handshake's to say.
 */
export const Connection = z.object({
  /** The connection, by the id the provider minted: what the acceptor quotes when it opens its own half. */
  connection_id: z.number().int().min(0).max(0xffffffff),
  /** The identity the provider authorized the connector under. */
  identity: Identity,
  /** Where the connector's connection to the provider came from, as the provider saw it. */
  address: z.union([z.ipv4(), z.ipv6()]),
});
export type Connection = z.infer<typeof Connection>;
