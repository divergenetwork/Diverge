// Asking how much of its own disk a dependency tool's container is using.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Dependency } from "../../../../../../daemon/reference/dependency.js";

/** Ask the daemon how much of its own disk a dependency tool's container is using now. Nothing is started for it: see `daemon.usage`. */
export const Frame = z.object({
  /** The dependency tool: its template, and whose it is. */
  dependency: Dependency,
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 182;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
