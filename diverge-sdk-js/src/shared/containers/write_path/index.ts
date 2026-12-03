// Naming the file to write, and hearing whether it landed.
//
// The first half of a write: a client opens a channel with a
// `request.Request`, and the provider answers on that same channel
// with a `response.Frame` once it knows. The content travels on a
// second channel the PROVIDER opens — see `write_bytes` — because only
// a responder can end a channel.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
