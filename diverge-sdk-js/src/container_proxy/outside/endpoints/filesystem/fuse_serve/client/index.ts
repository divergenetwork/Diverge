// The client side of a serve: what the server sends.
//
// `request` opens it — the subtree, once. `channel_request` is what the
// server opens on it: the nine asks, the cancel that ends the scope,
// and the tree. There is no `channel_response`: the proxy opens no
// channel on a serve; it answers. `execute`, flattened here, performs
// the exchange: a handle that asks one ask at a time, relays one as it
// came, opens the tree, and cancels the scope.

export * as channel_request from "./channel_request/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
