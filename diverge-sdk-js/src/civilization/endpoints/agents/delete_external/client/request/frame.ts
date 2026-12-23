// Forgetting an agent's record on another civilization.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Agent } from "../../../../../../civilization/reference/agent.js";
import { Remote } from "../../../../../../civilization/reference/remote.js";

/**
 * Ask the civilization to delete its record of an agent held on another
 * civilization, and to ask that civilization once to delete it there.
 */
export const Frame = z.object({
  /** The agent: by its name, or by its template and its index, which also reach an agent deleted since. See `reference.Agent`. */
  agent: Agent,
  /** The civilization the record is of, and the route to it, as the agent's `external` names them. Flattened, so `civilization` and `route` are this object's own. */
  ...Remote.shape,
  /** Served by another civilization: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 194;

/** The payload: the tag, then the frame as JSON, as every request of the civilization's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
