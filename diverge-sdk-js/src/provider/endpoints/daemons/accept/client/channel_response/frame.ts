// What a client's channel response frame carries on the provider's
// half of a relayed connection.

import type { ServerFrame } from "../../../../../../wire/frame/server.js";

/**
 * One frame the accepting daemon sends its connector, whole: the
 * daemon's own server frame, sealed after the handshake, carried as
 * the channel response's payload and read by nothing between.
 */
export type Frame = ServerFrame;

export { encodeServerFrame as encode, decodeServerFrame as decode } from "../../../../../../wire/frame/server.js";
