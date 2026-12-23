// Forgetting an agent's record on another daemon.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Agent } from "../../../../../../daemon/reference/agent.js";
import { Remote } from "../../../../../../daemon/reference/remote.js";

/**
 * Ask the daemon to delete its record of an agent held on another
 * daemon, and to ask that daemon once to delete it there.
 */
export const Frame = z.object({
  /** The agent: by its name, or by its template and its index, which also reach an agent deleted since. See `reference.Agent`. */
  agent: Agent,
  /** The daemon the record is of, and the route to it, as the agent's `external` names them. Flattened, so `daemon` and `route` are this object's own. */
  ...Remote.shape,
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 194;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
