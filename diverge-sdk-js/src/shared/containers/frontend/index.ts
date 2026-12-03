// A program's frontend: its own HTTP server, beneath `/frontend`.
//
// One exchange is one HTTP request: its `request.Head`, then its body;
// the answer is its `output` — the response's head, then its body. The
// rules:
//
// 1. Only a path beneath `/frontend` is reached, as
//    `request.reachable` states.
// 2. The request's body is the `input`: any number of `body`, then
//    `end`.
// 3. The output is exactly one `head`, then any number of `body`; or a
//    lone `error`.
// 4. An answer with status `101` switches the protocol: after it, the
//    input's `body` carries the bytes the page sends and the output's
//    `body` the bytes the program sends, until either side ends.

export * as input from "./input.js";
export * as output from "./output/index.js";
export * as request from "./request/index.js";
