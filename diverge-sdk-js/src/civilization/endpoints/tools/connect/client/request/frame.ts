// Connecting to a tool.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { AccountAgent } from "../../../../../../shared/mcp/attestation/account_agent.js";
import { Relay } from "../../../../../../shared/relay.js";

/**
 * Ask the civilization to serve a tool to an agent the account holds there:
 * start its container if it does not run, and answer the tool's MCP
 * exchanges on this scope. The scope keeps no lazy tool running: a
 * hold asked for on it does. The tool is named by its template alone:
 * the one of that template that is nobody's in particular.
 */
export const Frame = z.object({
  /** The tool template the tool was made from, by id. */
  template: z.string(),
  /**
   * The agent this connect is for: one the account holds on this
   * civilization, by its four members — see `AccountAgent` and
   * `accounts.agents` — with this tool attached. The account's own: no
   * member names another account. The tool is told it on every call,
   * and may ask that agent something over this connect.
   */
  agent: AccountAgent,
  /** Served by another civilization: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 81;

/** The payload: the tag, then the frame as JSON, as every request of the civilization's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
