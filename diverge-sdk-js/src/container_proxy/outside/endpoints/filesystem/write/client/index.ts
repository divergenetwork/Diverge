// The client side of a write: what the server sends.
//
// `request` opens it — the destination, once. `channel_response`
// answers the one channel the proxy opens: the content.
// `channel_request` is the one channel the server opens on it: its
// cancel. The server asks nothing else of a write it started; the
// content is an answer, not an ask. `execute`, flattened here,
// performs the exchange: the path and the content in, whether the file
// landed out.

export * as channel_request from "./channel_request/index.js";
export * as channel_response from "./channel_response/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
