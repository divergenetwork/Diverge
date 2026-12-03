// An interactive shell in a container, on a terminal.
//
// One shell on a pseudo-terminal: `/bin/bash` where the image has it,
// else `/bin/sh`, started in `/` with `TERM=xterm-256color`. What it is
// asked to start at is its `open.Open` size; what comes back is its
// `output` stream; what goes in is its `input`; and `session` is the
// terminal the provider holds by id. The rules:
//
// 1. The output is one stream, stdout and stderr together: `stdout`
//    per read, then exactly one `exited` or `signaled`; or a lone
//    `error` when no shell could start.
// 2. Input goes in at any time: `stdin` bytes as they come, in their
//    order, and `resize` setting its size.
// 3. Both are paced by their readers, each on its own.

export * as input from "./input.js";
export * as open from "./open/index.js";
export * as output from "./output.js";
export * as session from "./session.js";
