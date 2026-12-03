// What a server's channel response frame carries on the daemon's half
// of a relayed connection.

import type { ClientFrame } from "../../../../../../wire/frame/client.js";

/**
 * One frame the connector sends the accepting daemon, whole: the
 * connector's own client frame, sealed after the handshake, carried
 * as the channel response's payload and read by nothing between.
 */
export type Frame = ClientFrame;

export { encodeClientFrame as encode, decodeClientFrame as decode } from "../../../../../../wire/frame/client.js";
