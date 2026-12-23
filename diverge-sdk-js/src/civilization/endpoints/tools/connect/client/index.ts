// The client side of a connect: what a client sends.
//
// `request` opens the scope, and `channel_request` is every channel a
// client may open on it: the disconnect, the five MCP exchanges, and
// a hold.
// `channel_response` is what the holder of a connect answers a
// message the civilization sends over it. A client sends nothing else;
// there is no `response` here the way there is on the other side.
//
// And a way to use it: `execute` performs the exchange rather than
// describing it — hand it a `Handle` and the request, and get a
// handle on the tool.

export * as request from "./request/index.js";
export * as channel_request from "./channel_request/index.js";
export * as channel_response from "./channel_response/index.js";
export * from "./execute/index.js";
