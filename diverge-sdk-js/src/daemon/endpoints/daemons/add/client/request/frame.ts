// A daemons add request.

import { z } from "zod";
import { json, tagged, skipEmpty } from "../../../../../../wire/encode.js";
import { Identity } from "../../../../../../shared/identity.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Via } from "../../../../../../shared/via.js";

/**
 * Ask the daemon to record a remote daemon, the account of ours it is
 * reached as, and the address it is dialled at. The record's ID is
 * the hash of the two identities — see `DaemonId` — and the answer
 * carries it. A record of that ID already there is answered with it
 * and left as it is, its address with it: an address is changed by an
 * edit. The daemon dials the address from the moment the record is
 * kept, and keeps connections to it open for whatever uses the
 * record: the answer waits for none.
 */
export const Frame = z.object({
  /** What it is, in the caller's words. Absent, none. */
  description: z.string().optional(),
  /** The remote daemon, by the identity it answers a handshake as. */
  daemon: Identity,
  /** The identity this daemon presents to it, one of the host's, from whatever issuer: it need not be the remote's. */
  identity: Identity,
  /** Where the remote is dialled: `host:port`, or a URL with a scheme of its own. Required, and not checked here: see the rules of `daemon.endpoints.daemons`. */
  address: z.string(),
  /** The tags to put on it. Absent, none. */
  tags: skipEmpty(z.array(z.string())),
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
  /** Asked for others: see `Via`. Absent, the account asks for itself. */
  via: Via.optional(),
});
export type Frame = z.infer<typeof Frame>;


/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 130;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
