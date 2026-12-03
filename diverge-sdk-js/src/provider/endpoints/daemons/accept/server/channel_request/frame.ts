// What a server's channel request frame carries on an accept scope.

import { jsonOf } from "../../../../../../wire/decode.js";
import { json } from "../../../../../../wire/encode.js";
import { Connection } from "../../../../../../shared/daemons/connection.js";

/**
 * A connector arrived: the provider's half of its connection. What
 * arrives on the channel is the daemon's answer — its server frames,
 * one per channel response — and the daemon finishing the channel is
 * the daemon hanging up; a finish with nothing before it is the daemon
 * declining. The daemon's own half is a channel it opens, quoting the
 * id this carries.
 *
 * One thing to ask is a struct, and so no tag: the payload is the
 * `Connection` as JSON.
 */
export const Frame = Connection;
export type Frame = Connection;

/** The connection as JSON, and nothing in front of it. */
export function encode(frame: Frame): Uint8Array {
  return json({ connection_id: frame.connection_id, identity: { issuer: frame.identity.issuer, subject: frame.identity.subject }, address: frame.address });
}

/** The connection out of its JSON. */
export function decode(bytes: Uint8Array): Frame {
  return Connection.parse(jsonOf(bytes));
}
