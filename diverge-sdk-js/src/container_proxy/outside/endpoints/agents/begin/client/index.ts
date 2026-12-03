// The client side of an agent container begin: what the server sends.
//
// `request` opens the scope. `channel_request` reaches into the
// container once it has begun. `channel_response` answers the
// channels the proxy opens. `execute`, flattened here, performs the
// exchange rather than describing it: hand it the `Handle` to the
// proxy and the agent, and get back the scope's handle, the asks the
// proxy opens and the agent's conversation.

export * as channel_request from "./channel_request/index.js";
export * as channel_response from "./channel_response/index.js";
export * as request from "./request/index.js";
export * from "./execute/index.js";
