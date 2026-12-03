// The client side of an exec: what the server sends.
//
// `request` opens it — the command, once. `channel_request` cancels
// it, killing the command, and is the only other thing the server ever
// sends on it. `execute`, flattened here, performs the exchange: the
// output as a stream, and the handle that cancels it.

export * as channel_request from "./channel_request/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
