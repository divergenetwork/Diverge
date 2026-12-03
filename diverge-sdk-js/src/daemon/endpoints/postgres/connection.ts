// One connection open through the database: a container's, or a
// client's.

import { z } from "zod";
import type { Keyed } from "../../../shared/listing/keyed.js";
import { Creator } from "../../creator/creator.js";
import { Container } from "./container.js";
import { Compartment } from "./compartments/compartment.js";

/** A connection's own members, beside its holder. */
const Members = z.object({
  /** The daemon's number for this connection, given when it is opened and never again: what tells two connections of one holder apart, and what a listing keys by. */
  id: z.number().int().nonnegative(),
  /** The compartment it reaches, the one its holder named. */
  compartment: Compartment,
  /** When it was opened, by the daemon's clock: an RFC 3339 timestamp in UTC. */
  opened: z.iso.datetime({ offset: true }),
});

/**
 * One connection held open through the database now: the daemon's
 * number for it, who holds it — the `Holder`, flattened, so the item
 * carries `container` or `client`, one of the two — which compartment
 * the connection reaches, and when it was opened. A holder of several
 * is listed once per connection, each by its id. A list sends them
 * oldest opened first.
 */
export const Connection = z.union([
  /** Held by a container, whose driver opened it. */
  Members.extend({ container: Container }),
  /** Held by whoever opened it with a `compartments.connect`. */
  Members.extend({ client: Creator }),
]);
export type Connection = z.infer<typeof Connection>;

/** Keyed by the id. */
export const key: Keyed<Connection> = (connection) => connection.id;
