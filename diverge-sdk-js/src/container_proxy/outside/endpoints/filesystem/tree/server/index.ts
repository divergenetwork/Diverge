// The server side of a tree: what the proxy sends.
//
// `response` is the whole of it — a stream, for as long as the scope
// lives. There is no `channel_request`: the proxy opens no channels of
// its own to answer a tree. And no `channel_response`, though the
// server does open one — the cancel is not answered on its own
// channel; what answers it is the scope's finish, which is
// `response`'s.

export * as response from "./response/index.js";
