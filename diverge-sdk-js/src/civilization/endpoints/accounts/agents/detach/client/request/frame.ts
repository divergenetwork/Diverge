// Detaching a tool from an agent an account holds.

import { z } from "zod";
import { json, tagged } from "../../../../../../../wire/encode.js";
import { Relay } from "../../../../../../../shared/relay.js";
import { Reference } from "../../../../../../../civilization/endpoints/accounts/reference.js";
import { AccountAgent } from "../../../../../../../shared/mcp/attestation/account_agent.js";

/** Ask the civilization to detach a tool from an agent an account holds. */
export const Frame = z.object({
  /**
   * The account that holds the agent, by identity. Absent, the account
   * the request is served for. Naming another needs the grant over that
   * account.
   */
  account: Reference.optional(),
  /** The agent: the civilization it is of, its template and its index there. Flattened, so its four members are this object's own. */
  ...AccountAgent.shape,
  /**
   * The tool, by its tool template's id: the tool of that template that
   * is nobody's in particular.
   */
  tool: z.string(),
  /** Served by another civilization: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 193;

/** The payload: the tag, then the frame as JSON, as every request of the civilization's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
