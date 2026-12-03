// What a client's channel response frame carries on the frames
// channel of a connect.

import type { ClientFrame } from "../../../../../../wire/frame/client.js";

/**
 * One frame the connector sends the acceptor, whole: its own client
 * frame, sealed after the handshake, carried as the channel
 * response's payload and read by nothing between.
 */
export type Frame = ClientFrame;

export { encodeClientFrame as encode, decodeClientFrame as decode } from "../../../../../../wire/frame/client.js";
