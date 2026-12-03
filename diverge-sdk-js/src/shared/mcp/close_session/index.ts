// Ending one caller's MCP session.
//
// A request opens the channel and carries nothing but the session it
// names, and a frame answers it, once. The rules:
//
// 1. The session closed is the one the request's caller names, by its
//    `session.key`; the caller is the whole of the request, as
//    `session.Sessioned` carries it.
// 2. Closing a session ends it: its client to the server cancelled,
//    and nothing dialled on it again. The caller's next exchange, if
//    one comes, makes a new session.
// 3. Closing a session that is not open is closing it: the answer is
//    `closed` all the same.
// 4. The caller's side asks it when the session is over on its side,
//    so a tool container's proxy holds no session for a caller that
//    will never use it again.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
