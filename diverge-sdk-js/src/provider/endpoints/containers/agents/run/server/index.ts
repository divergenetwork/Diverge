// What the provider sends on an agent container run: the response
// frames of the main stream, the channels it opens into the caller,
// and its answers on the channels the caller opens.

export * as channel_request from "./channel_request/index.js";
export * as channel_response from "./channel_response/index.js";
export * as response from "./response/index.js";
