// The client side of a terminal: what the server sends.
//
// `request` opens it at a size. `channel_request` is everything the
// server puts in after: stdin, a resize, the cancel. `execute`,
// flattened here, performs it: the output as a stream, and the handle
// that writes.

export * as channel_request from "./channel_request/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
