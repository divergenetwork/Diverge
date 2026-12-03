// The client side of a mount: what the server sends.
//
// `request` opens the scope — a path and a kind, once.
// `channel_response` answers the asks the proxy opens on it. There is
// no `channel_request`: the server opens no channel on a mount; it has
// everything it needs from the path. `execute`, flattened here,
// performs the exchange rather than describing it: hand it the
// `Handle` to the proxy, the path and the kind, and get back the
// mount's handle and the asks it makes.

export * as channel_response from "./channel_response/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
