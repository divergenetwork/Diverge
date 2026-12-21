// Putting tags on a compartment.

import { z } from "zod";
import { json, tagged } from "../../../../../../../wire/encode.js";
import { Relay } from "../../../../../../../shared/relay.js";
import { Via } from "../../../../../../../shared/via.js";
import { Compartment } from "../../../compartment.js";

/**
 * Ask the daemon to put tags on a compartment. A tag held already is held still, and
 * is not a failure.
 */
export const Frame = z.object({
  /** Which compartment. An agent is named by its name or by its template and index. */
  compartment: Compartment,
  /** The tags, one by one. Empty changes nothing and is not a failure. */
  tags: z.array(z.string()),
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
  /** Asked for others: see `Via`. Absent, the account asks for itself. */
  via: Via.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 170;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
