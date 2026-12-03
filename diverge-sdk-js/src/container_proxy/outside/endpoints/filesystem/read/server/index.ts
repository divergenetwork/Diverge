// The server side of a read: what the proxy sends.
//
// `response` is the whole of it — pieces, then the finish, or an error
// last. There is no `channel_request`: the proxy opens no channels of
// its own to answer a read. And no `channel_response`, because the
// server opens none for it to answer.

export * as response from "./response/index.js";
