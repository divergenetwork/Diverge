// The client side of a tree: what the server sends.
//
// `request` opens it — the paths to leave out, once. `channel_request`
// closes it, and is the only other thing the server ever sends on it:
// everything in between travels the other way. `execute`, flattened
// here, performs the exchange: the tree as a stream, and the handle
// that cancels it.

export * as channel_request from "./channel_request/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
