// Editing an agent.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Agent } from "../../../../../../civilization/reference/agent.js";
import { Patch } from "../../../../../../civilization/patch/operation.js";

/**
 * Ask the civilization to change an agent: a JSON Patch over its `Editable`,
 * applied whole or not at all. While the agent runs its `tools` may change and
 * nothing else may: any other difference is `active`. The image, the limits and
 * the arguments are never editable.
 */
export const Frame = z.object({
  /** The agent: by name, or by template and index. */
  agent: Agent,
  /** The operations, in order: see `civilization.patch`. Empty changes nothing. */
  patch: Patch,
  /** Served by another civilization: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 6;

/** The payload: the tag, then the frame as JSON, as every request of the civilization's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
