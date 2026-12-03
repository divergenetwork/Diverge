// The caller's half of a database connection: what the container
// wrote, verbatim.

import type { Answered } from "../answered.js";
import * as postgres from "../../../../../shared/containers/postgres/response/frame.js";

/** The bytes the container wrote, one piece per frame, never parsed; the finish is the container's socket ended. Nothing refuses. */
export const Postgres: Answered<Uint8Array, never> = (payload) => ({ item: postgres.decode(payload) });
