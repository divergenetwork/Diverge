// Connecting to a tool.

import { z } from "zod";
import { json, tagged } from "../../../../../../wire/encode.js";
import { ConnectedAgent } from "../../../../../../shared/mcp/attestation/connected.js";
import { Relay } from "../../../../../../shared/relay.js";

/**
 * Ask the daemon to serve a tool: start its container if it does not
 * run, hold it, and answer the tool's MCP exchanges on this scope.
 * The tool is named by its template alone: the one of that template
 * that is nobody's in particular. A tool that is one agent's own is
 * served to no connect, another daemon's tool is not served on, and a
 * connect makes no tool: each is `not_found`. While the scope is open
 * the tool is held by it exactly as by an active agent that has it.
 * Any requester the grants reach may open one: an account, an agent's
 * container or a tool's.
 * Every exchange is stamped with the `Caller` as the daemon attests
 * whoever opened the scope: an account as a `client`, an agent's
 * container as the `agent` it is, a tool's container as a `tool`. A
 * client's and a tool's scope is one MCP session in the tool, closed
 * when the scope ends; an agent's is the session its own calls into
 * the tool ride, which the scope's end does not close.
 */
export const Frame = z.object({
  /** The tool template the tool was made from, by id. */
  template: z.string(),
  /**
   * The agent of the caller's this connect is held for, by its
   * template and its index on the caller's own daemon: what a daemon
   * states when it opens a connect for one of its agents. The tool is
   * told it, as the account's word, on every call — see
   * `ConnectedAgent` — and may ask that agent something over this
   * connect. Absent for a connect made for no agent, which is asked
   * nothing. Only an account's connect states one.
   */
  agent: ConnectedAgent.optional(),
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 81;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
