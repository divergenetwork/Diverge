// Listing the agents accounts hold, narrowed, and keeping the list.

import { z } from "zod";
import { json, tagged } from "../../../../../../../wire/encode.js";
import { Relay } from "../../../../../../../shared/relay.js";
import { Filter } from "./filter.js";

/**
 * Ask the civilization for the agents accounts hold, narrowed. Everything is
 * optional, and a request with none of it — `{}` on the wire — is every
 * agent the caller's grants reach. The members but `count` together
 * are the filter. The civilization applies the filter, oldest first, and
 * sends each agent it lets through as an `Agent`, and keeps sending as
 * the agents change.
 */
export const Frame = z.object({
  ...Filter.shape,
  /** How many agents the list is kept to, counting what matches and not what the filter reads: the first that many that match are the list, and one leaving that window is removed as one entering it is added. `0` is a list of nothing, told whole at once. Absent, no cap. */
  count: z.number().int().nonnegative().optional(),
  /** Served by another civilization: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 185;

/** The payload: the tag, then the frame as JSON, as every request of the civilization's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
