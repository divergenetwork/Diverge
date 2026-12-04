// Asking how much of its own disk a connected standalone tool's container is using.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { ConnectedStandaloneTool } from "../../../../../../daemon/reference/connected_standalone_tool.js";

/** Ask the daemon how much of its own disk a connected standalone tool's container is using now. Nothing is started for it: see `daemon.usage`. */
export const Frame = z.object({
  /** The connected tool: by the name this daemon holds it under, or by its daemon, its tool there and its index. */
  tool: ConnectedStandaloneTool,
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 184;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
