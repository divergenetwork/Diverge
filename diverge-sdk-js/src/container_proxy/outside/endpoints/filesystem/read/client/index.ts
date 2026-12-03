// The client side of a read: what the server sends.
//
// `request` asks — one file, once — and `channel_request` is the one
// channel opened on the scope: its cancel. There is no
// `channel_response`: a read is one question, and nothing is asked back
// on it. `execute`, flattened here, performs the exchange: the file's
// bytes as a stream.

export * as channel_request from "./channel_request/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
