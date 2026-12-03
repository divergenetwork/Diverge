// One thing the tool's main stream says: the proxy's word that the
// container went active, or inactive.

import { z } from "zod";

/**
 * What a reader of a tool container's main stream gets, one at a
 * time: the two things it carries after its opening, as the run's
 * response frame carries them — the proxy's own `active` when an MCP
 * exchange is in flight where none was, and `inactive` when the last
 * in flight has been answered. One type for both layers: the provider
 * reads it off the proxy's begin stream, and the caller reads it off
 * the run's.
 */
export const Event = z.union([
  /** An exchange is in flight where none was: the container is serving until the matching `inactive`. */
  z.literal("active"),
  /** The last exchange in flight has been answered. The container is idle until the next exchange. */
  z.literal("inactive"),
]);
export type Event = z.infer<typeof Event>;
