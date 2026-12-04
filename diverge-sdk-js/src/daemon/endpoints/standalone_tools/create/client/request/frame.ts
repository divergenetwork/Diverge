// Creating a tool from a template.

import { z } from "zod";
import { json, tagged, skipEmpty } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Inner } from "../../../../../../daemon/create/inner.js";
import { Expose } from "../../../../../../daemon/expose/expose.js";

/**
 * Ask the daemon to make a tool: from a template by its id, under a
 * name if one is given,
 * pinned to a provider with that provider's volumes mounted, and
 * with providers' volumes served live over FUSE — `create.Inner`,
 * flattened, and the name. Nothing runs at a create. A name is unique
 * among the caller's tools — a namespace of their own, so a tool and
 * an agent may share one — else `in_use`. What the tool may ask of the
 * daemon is not here: its container declares it at its registration,
 * every time it starts.
 */
export const Frame = z.object({
  ...Inner.shape,
  /** What of this tool is reached at a public URL beside what its template exposes: the tool's own, which an edit changes. Absent when empty. */
  expose: skipEmpty(z.array(Expose)),
  /** The name, if the tool is to have one; unique among the caller's tools. Absent, none. */
  name: z.string().optional(),
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 15;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
